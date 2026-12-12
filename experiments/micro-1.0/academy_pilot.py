"""Synthetic-only Academy pilot with paired Norwegian continuation checks."""
import json
import resource
import tempfile
import time
from pathlib import Path

import torch

from train import PRESETS, BOS, load, train, total_loss
from generate import open_model, generate
from aha_tokenizer import fit
from dialectical_language_corpus import assemble


# Counterbalanced pairs reuse answers to reduce fixed answer preferences.
PAIRS = {
    "grammar": [
        ("Hun kjøpte et", "Hun kjøpte en", " hus", " bil"),
        ("Huset er", "Bilen er", " rødt", " rød"),
        ("Eitt barn er", "To barn er", " lite", " små"),
        ("Vi har", "Vi skal", " spist", " spise"),
    ],
    "comprehension": [
        ("Ada tok bussen. Ada tok", "Ada tok toget. Ada tok", " bussen", " toget"),
        ("Ola bor i Oslo. Ola bor i", "Ola bor i Alta. Ola bor i", " Oslo", " Alta"),
        ("Kari ga Liv ei bok. Boka gikk til", "Liv ga Kari ei bok. Boka gikk til", " Liv", " Kari"),
        ("Per valde te. Per drakk", "Per valde saft. Per drakk", " te", " saft"),
    ],
    "reasoning": [
        ("To pluss én er", "To minus én er", " tre", " én"),
        ("I dag er det mandag. I morgen er det", "I dag er det onsdag. I morgen er det", " tirsdag", " torsdag"),
        ("A er større enn B. Størst er", "B er større enn A. Størst er", " A", " B"),
        ("Alle fuglar har vengjer. Ei kråke er ein fugl. Har ho vengjer?",
         "Ingen fisk har vengjer. Ein torsk er ein fisk. Har han vengjer?", " Ja", " Nei"),
    ],
}


@torch.no_grad()
def evaluate_pairs(model, tok):
    model.eval()

    def score(prompt, answer):
        prefix = [BOS] + tok.encode(prompt)
        suffix = tok.encode(answer)
        ids = torch.tensor([prefix + suffix])
        logits = model(ids[:, :-1])[0, len(prefix)-1:]
        return -float(torch.nn.functional.cross_entropy(logits, ids[0, len(prefix):]))

    results = {}
    for domain, pairs in PAIRS.items():
        wins = both = 0
        for left, right, a, b in pairs:
            first = score(left, a) > score(left, b)
            second = score(right, b) > score(right, a)
            wins += first + second
            both += first and second
        results[domain] = dict(correct=wins, questions=2*len(pairs), both=both)
    return results


def pilot(folder):
    root = folder / "synthetic"
    assemble(root)
    tokenizer = folder / "tokenizer.json"
    fit(root / "corpus", tokenizer, vocab_size=512, allow_demo=True)
    tok, meta = load(tokenizer)
    if meta["mode"] != "demo":
        raise ValueError("Expected demo mode")
    return {name: measure(folder, root, tokenizer, name)
            for name in ("wide-insight", "academy-3")}


def measure(folder, root, tokenizer, preset):
    run = folder / preset
    start = time.monotonic()
    report = train(root / "corpus", tokenizer, run, steps=50, batch_size=2,
          allow_demo=True, preset=preset, validation_interval=10)
    elapsed = time.monotonic() - start
    model, tok, _ = open_model(run / "micro-best.pt", tokenizer)
    generate(model, tok, "Hva skjer hvis lyset slukker?", count=8, temperature=0)
    results = evaluate_pairs(model, tok)
    parameters = sum(p.numel() for p in model.parameters())
    block = PRESETS[preset]["block"]
    x = torch.randint(0, 256, (1, block + 1))
    model.train()
    start = time.monotonic()
    loss = total_loss(model, x[:, :-1], x[:, 1:]) / block
    loss.backward()
    if not torch.isfinite(loss) or not all(torch.isfinite(p.grad).all() for p in model.parameters()):
        raise RuntimeError("Nonfinite full-context result")
    if not model.position.weight.grad[-1].abs().sum():
        raise RuntimeError("Last position unused")
    full_seconds = time.monotonic() - start
    try:
        model(x)
    except ValueError:
        pass
    else:
        raise RuntimeError("Exceeded context limit")
    return dict(config=model.config, parameters=parameters, fp32_adam_bytes=16*parameters,
                best_step=report["best_validation_step"], validation_loss=report["best_validation_loss"],
                initial_loss=report["initial_validation_loss"], train_tokens=report["tokens_processed"],
                short_run_seconds=elapsed, full_forward_backward_seconds=full_seconds,
                peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                norwegian=results, public_archives_used=False)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        print("AHA_ACADEMY " + json.dumps(pilot(Path(directory))))
