"""Isolated CPU experiment. No checkpoint promotion or user-supplied data."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import random

import torch
from train import Micro, batch, total_loss, train
from generate import generate, open_model
from evaluate import normalized, answer_line
from alpha_launch import prepare_demo
from aha_tokenizer import fit, PAD
from academy_norwegian_12 import curriculum, grammar, dialogue, tokenizer, encode

PROBES = (
    "Kilde:\nPlanter bruker lysenergi til å danne sukker fra vann og karbondioksid.\n"
    "Spørsmål: Hva er fotosyntese?\nSvar:",
    "prøven er varm. prøven er ikke varm. Hva bør vi teste?",
)


def emit(**values):
    print("ACADEMY12 "+json.dumps(values, ensure_ascii=False, sort_keys=True), flush=True)


def sample(model, tok, text, count):
    return generate(model, tok, text, count=count, temperature=0)


def probe(model, tok):
    results = []
    for prompt in PROBES:
        s = sample(model, tok, prompt, 16)
        results.append(dict(text=s["continuation"], stop=s["stop"], tokens=s["generated_tokens"],
                            valid=s["valid_utf8"], blank=not s["continuation"].strip()))
    return results


def diagnose():
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        root = prepare_demo(work)
        token_file = work/"tok.json"
        fit(root, token_file, vocab_size=512, allow_demo=True)
        for steps in (25, 150):
            out = work/str(steps)
            train(root, token_file, out, steps=steps, batch_size=4, seed=42,
                  preset="wide-long", validation_interval=steps, allow_demo=True)
            model, tok, _ = open_model(out/"micro-best.pt", token_file)
            emit(arm="original", steps=steps, samples=probe(model,tok))


def score(model, tok, validation):
    metrics = {}
    examples = {}
    for skill, question, answer in validation:
        pred = sample(model, tok, question, 40)
        text = pred["continuation"]
        output = answer_line(text)
        valid = pred["valid_utf8"]
        m = metrics.setdefault(skill,dict(n=0, correct=0, blank=0, invalid=0))
        m["n"] += 1
        m["correct"] += int(valid and normalized(output) == normalized(answer))
        m["blank"] += int(not text.strip())
        m["invalid"] += int(not valid)
        examples.setdefault(skill, dict(expected=answer, generated=output))
    return metrics, examples


def experiment(extended, seed, validation):
    tok = tokenizer()
    data = defaultdict(list)
    for row in curriculum(extended):
        data[row[0]].append(encode(tok,row))
    skills = sorted(data)
    torch.manual_seed(seed)
    rng = random.Random(seed)
    model = Micro(tok.vocab_size, block=128, width=96, heads=4, layers=3)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
    arm = "expanded" if extended else "control"
    for step in range(1, 1001):
        model.train()
        rows = [rng.choice(data[rng.choice(skills)]) for _ in range(16)]
        size = max(len(x) for x,y in rows)
        x,y = batch([(a+[PAD]*(size-len(a)), b+[PAD]*(size-len(b))) for a,b in rows])
        optimizer.zero_grad(set_to_none=True)
        loss = total_loss(model,x,y)/(y!=PAD).sum()
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step in (300,1000):
            metrics, examples = score(model,tok,validation)
            emit(arm=arm,seed=seed,steps=step,metrics=metrics,examples=examples,
                 samples=probe(model,tok))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, choices=(42,73), required=True)
    seed = parser.parse_args().seed
    torch.set_num_threads(2)
    if seed == 42:
        diagnose()
    validation = list(grammar("validation")) + list(dialogue("validation"))
    for extended in (False,True):
        experiment(extended, seed, validation)
