"""Academy 3.2: fixed synthetic schedule, no external inputs or saved weights."""
import json
import random
import tempfile
from pathlib import Path

import torch
from torch.nn import functional as F

# Explicit sibling import: knowledge/academy_pilot.py has a different purpose.
import importlib.util
_pilot_spec = importlib.util.spec_from_file_location("micro_academy_pilot_local", Path(__file__).with_name("academy_pilot.py"))
_pilot = importlib.util.module_from_spec(_pilot_spec)
_pilot_spec.loader.exec_module(_pilot)
assemble, evaluate_pairs, fit, open_model, recall, train = (
    _pilot.assemble, _pilot.evaluate_pairs, _pilot.fit, _pilot.open_model, _pilot.recall, _pilot.train
)
from train import BOS, PAD, PROMPT_BOUNDARY, batch, checked_trainer_rows, total_loss, training_parts, windows


TRAIN = [
    ("Koden er ", ". Vi ventet i gangen.", " Hva var koden? Svar: "),
    ("På arket står det ", ". Det blåste ute.", " Hva stod på arket? Svar: "),
    ("Hugs talet ", ". Sola skin i dag.", " Kva var talet? Svar: "),
]
HELD = [
    ("Nummeret på nøkkelen var ", ". En bil kjørte forbi.", " Hvilket nummer hadde nøkkelen? Svar: "),
    ("På lappen las eg ", ". Det var kaldt i lufta.", " Kva siffer las eg? Svar: "),
]


def examples(tok, template, length, digits):
    start, middle, end = template
    prefix = [BOS] + tok.encode(start)
    question = tok.encode(end)
    filler = tok.encode(middle)
    gap = length - len(prefix) - len(question) - 1
    if gap < 1:
        raise ValueError("Prompt exceeds context")
    suffix = (filler * (gap // len(filler) + 1))[:gap] + question
    return torch.tensor([prefix + [digit] + suffix for digit in digits])


@torch.no_grad()
def transfer(model, tok, lengths):
    model.eval()
    results = {}
    for length in lengths:
        hits = paired = full_vocab = 0
        for template in HELD:
            for a in range(48, 58, 2):
                digits = [a, a + 1]
                inputs = examples(tok, template, length, digits)
                logits = model.output(model.features(inputs)[:, -1])
                first = bool(logits[0, a] > logits[0, a + 1])
                second = bool(logits[1, a + 1] > logits[1, a])
                hits += first + second
                paired += first and second
                full_vocab += int((logits.argmax(1) == torch.tensor(digits)).sum())
        results[length] = dict(correct=hits, pairs=paired, top1=full_vocab, questions=20)
    return results


def run(folder):
    root = folder / "synthetic"
    assemble(root)
    tokenizer = folder / "tokenizer.json"
    fit(root / "corpus", tokenizer, vocab_size=512, allow_demo=True)
    out = folder / "baseline"
    train(root / "corpus", tokenizer, out, steps=300, batch_size=2,
          allow_demo=True, preset="academy-3", validation_interval=50)
    model, tok, meta = open_model(out / "micro.pt", tokenizer)
    _, mode, rows, _ = checked_trainer_rows(root / "corpus", "train")
    if mode != "demo" or meta["mode"] != "demo":
        raise ValueError("Synthetic data required")
    practice = windows((training_parts(r, PROMPT_BOUNDARY) for r in rows), tok, 512)
    rng = random.Random(32)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0002)
    history = {0: transfer(model, tok, [128, 512])}
    before = evaluate_pairs(model, tok)
    for step in range(1, 1001):
        model.train()
        optimizer.zero_grad(set_to_none=True)
        if step % 4 == 0:
            x, y = batch(rng.choices(practice, k=2))
            loss = total_loss(model, x, y) / (y != PAD).sum()
        else:
            limit = (128, 192, 320, 512)[(step - 1) // 250]
            digits = rng.sample(range(48, 58), 2)
            x = examples(tok, rng.choice(TRAIN), rng.randint(96, limit), digits)
            logits = model.output(model.features(x)[:, -1])
            loss = F.cross_entropy(logits, torch.tensor(digits))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
        if step % 250 == 0:
            history[step] = transfer(model, tok, [128, 512])
            print("ACADEMY_STAGE", step, history[step], flush=True)
    return dict(history=history, extended=transfer(model, tok, [1024, 4096]),
                original_recall=recall(model, tok), before=before,
                after=evaluate_pairs(model, tok), public_archives_used=False)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print("AHA_ACADEMY " + json.dumps(run(Path(folder))))
