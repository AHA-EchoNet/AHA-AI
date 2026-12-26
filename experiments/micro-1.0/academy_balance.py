"""Fixed synthetic 3.3 experiment. Evaluation prompts never enter the optimizer."""
import json
import random
import sys
import tempfile
from pathlib import Path

import torch

from academy_curriculum import TRAIN, examples, transfer
from academy_curriculum import assemble, evaluate_pairs, fit, open_model, recall, train
from train import BOS, PAD, batch, checked_trainer_rows, total_loss, training_parts, PROMPT_BOUNDARY, windows


# Each domain uses separate training and evaluation values and phrasing.
TASKS = {
    "name": ("Vakten heter {}. Hvem er på vakt?", "I dag er {} på jobb. Hvem arbeider i dag?",
             ["Mia", "Tom", "Roy", "Liv"], ["Ina", "Jan", "Una", "Ole"]),
    "place": ("Turen går til {}. Hvor ender turen?", "Vi reiser til {}. Hva er reisemålet?",
              ["Bodø", "Oslo", "Moss", "Alta"], ["Voss", "Molde", "Hamar", "Bergen"]),
    "event": ("I går var det {}. Hva skjedde i går?", "De arrangerte {} i kveld. Hva arrangerte de?",
              ["møte", "fest", "kurs", "valg"], ["konsert", "løp", "debatt", "kamp"]),
    "cause": ("Vi stoppet på grunn av {}. Hva var årsaken?", "Ferja ble innstilt på grunn av {}. Hva var grunnen?",
              ["vind", "is", "regn", "kø"], ["tåke", "storm", "snø", "motorfeil"]),
}


def language_pair(step, rng):
    if step % 2:
        a, b = rng.sample(["Siv", "Tor", "Kim", "May"], 2)
        return [(f"{x} løper raskere enn {y}. Hvem er raskest?", x)
                for x, y in ((a, b), (b, a))]
    a, b = rng.choice([("Treet", "Blomsten"), ("Brevet", "Boken"), ("Eplet", "Pæren")])
    x, y = rng.choice([("fint", "fin"), ("lite", "liten"), ("grønt", "grønn")])
    return [(a + " er", x), (b + " er", y)]


def answer_batch(tok, pairs):
    rows = []
    for prompt, answer in pairs:
        prefix = [BOS] + tok.encode(prompt)
        suffix = tok.encode(" " + answer)
        rows.append((prefix + suffix[:-1], [PAD] * (len(prefix) - 1) + suffix))
    width = max(len(x) for x, _ in rows)
    return batch([(x + [PAD] * (width-len(x)), y + [PAD] * (width-len(y))) for x, y in rows])


@torch.no_grad()
def held_out(model, tok):
    model.eval()
    results = {}
    for name, (_, prompt, _, values) in TASKS.items():
        correct = both = 0
        for i, a in enumerate(values):
            for b in values[i+1:]:
                options = [(prompt.format(v), answer) for v in (a, b) for answer in (a, b)]
                x, y = answer_batch(tok, options)
                loss = torch.nn.functional.cross_entropy(model(x).transpose(1, 2), y,
                                                         ignore_index=PAD, reduction="none")
                scores = (loss.sum(1) / (y != PAD).sum(1)).tolist()
                left, right = scores[0] < scores[1], scores[3] < scores[2]
                correct += left + right
                both += left and right
        results[name] = [correct, both]
    return results


def measure(model, tok, step):
    scores = evaluate_pairs(model, tok)
    print("ACADEMY_BALANCE", json.dumps(dict(step=step, norwegian=scores,
          unseen=held_out(model, tok), digits=transfer(model, tok, [128, 512]))), flush=True)


def run(folder, seed):
    root = folder / "synthetic"
    assemble(root)
    tokenizer = folder / "tokenizer.json"
    fit(root / "corpus", tokenizer, vocab_size=512, allow_demo=True)
    out = folder / "baseline"
    train(root / "corpus", tokenizer, out, steps=300, batch_size=2, seed=seed,
          allow_demo=True, preset="academy-3", validation_interval=50)
    model, tok, meta = open_model(out / "micro.pt", tokenizer)
    _, mode, rows, _ = checked_trainer_rows(root / "corpus", "train")
    if mode != "demo" or meta["mode"] != "demo":
        raise ValueError("Expected synthetic corpus")
    practice = windows((training_parts(r, PROMPT_BOUNDARY) for r in rows), tok, 128)
    rng = random.Random(33)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0002)
    measure(model, tok, 0)
    for step in range(1, 5001):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        task = (step - 1) % 5
        if task == 0:
            x, y = batch(rng.choices(practice, k=2))
        elif task == 1:
            digits = rng.sample(range(48, 58), 2)
            x = examples(tok, rng.choice(TRAIN), rng.randint(96, 160), digits)
            y = torch.full_like(x, PAD)
            y[:, -1] = torch.tensor(digits)
        elif task == 2:
            template, _, values, _ = rng.choice(list(TASKS.values()))
            x, y = answer_batch(tok, [(template.format(v), v) for v in rng.sample(values, 2)])
        else:
            x, y = answer_batch(tok, language_pair(task, rng))
        loss = total_loss(model, x, y) / (y != PAD).sum()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
        if step in (1000, 2500, 5000):
            measure(model, tok, step)
    print("ACADEMY_FINAL", json.dumps(dict(seed=seed, original=recall(model, tok),
          extended=transfer(model, tok, [1024, 4096]), public_archives_used=False)))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder), int(sys.argv[1]))
