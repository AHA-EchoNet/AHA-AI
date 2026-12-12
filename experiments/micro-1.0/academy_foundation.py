"""Synthetic Norwegian next-token experiment with equal sample schedules."""
import hashlib
import json
import random
import sys
import tempfile
from pathlib import Path

import torch

from academy_binding import probe
from academy_pilot import assemble, evaluate_pairs, fit, open_model
from train import (Micro, PAD, PRESETS, WHOLE_TEXT, batch, checked_trainer_rows,
                   evaluate, load, total_loss, windows)


def stories():
    # Each scene has two people and a distinct location, cause and consequence.
    names = "Nora Sondre Inga Nils Frida Magnus Sigrid Aksel".split()
    scenes = [
        ("på biblioteket", "en bok", "boka", "lånekortet var borte", "fant kortet i en lomme"),
        ("på stasjonen", "en billett", "billetten", "automaten var tom for papir", "fikk hjelp i skranken"),
        ("på verkstedet", "en sykkel", "sykkelen", "bremsen var ødelagt", "skiftet bremseklossene"),
        ("på kjøkkenet", "en kake", "kaka", "ovnen var kald", "satte på varmen"),
        ("på brygga", "en båt", "båten", "vinden var for sterk", "ventet til vinden stilnet"),
        ("i hagen", "en plante", "planten", "jorda var tørr", "hentet vann i en bøtte"),
        ("på kontoret", "en rapport", "rapporten", "skriveren var tom for blekk", "byttet blekkpatron"),
        ("i butikken", "en pakke", "pakken", "adressen var utydelig", "skrev adressen på nytt"),
    ]
    for first in names:
        for second in names:
            if first == second:
                continue
            for place, thing, noun, cause, action in scenes:
                yield f"{first} og {second} møttes {place}. Det var et problem med {thing}. Fordi {cause}, måtte de finne en løsning. {second} {action}."
                yield f"Da {first} kom innom, var {second} allerede {place}. De snakket om {noun}. Hva var galt? {cause.capitalize()}. Derfor var det {second} som {action}."
                yield f"Det var {first} som oppdaget at {cause}. {second} {action}. Senere fortalte {first} hva som hadde skjedd {place}."


def run(folder, preset, rate, mode):
    torch.set_num_threads(2)
    torch.manual_seed(42)
    root = folder / "synthetic"
    assemble(root)
    corpus = root / "corpus"
    output = Path("synthetic-checkpoint")
    output.mkdir()
    model_file = output / "tokenizer.json"
    fit(corpus, model_file, vocab_size=512, allow_demo=True)
    tok, meta = load(model_file)
    cid, kind, rows, checksum = checked_trainer_rows(corpus, "train")
    vid, valid_kind, validation, _ = checked_trainer_rows(corpus, "validation")
    if not (kind == valid_kind == meta["mode"] == "demo" and
            cid == vid == meta["corpus_id"] and checksum == meta["train_sha256"]):
        raise ValueError("Synthetic corpus mismatch")
    added = list(stories()) if mode == "expanded" else []
    if len(set(added)) != len(added) or set(added).intersection(r["text"] for r in validation):
        raise ValueError("Duplicate story or overlap")
    model = Micro(tok.vocab_size, **PRESETS[preset])
    optimizer = torch.optim.AdamW(model.parameters(), lr=rate)
    original = windows((r["text"] for r in rows), tok, 128)
    extra = windows(added, tok, 128) if added else original
    valid = windows((r["text"] for r in validation), tok, 128)
    rng = random.Random(35)
    history = []
    trained = 0
    best = float("inf")
    checkpoint = output / "micro.pt"
    for step in range(1, 1201):
        model.train()
        x, y = batch([rng.choice(original), rng.choice(extra)])
        count = int((y != PAD).sum())
        trained += count
        optimizer.zero_grad(set_to_none=True)
        loss = total_loss(model, x, y) / count
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        optimizer.step()
        if step % 300 == 0:
            value, _ = evaluate(model, valid, 4)
            history.append(value)
            if value < best:
                best = value
                torch.save(dict(config=model.config, state_dict=model.state_dict(), step=step,
                                mode="demo", corpus_id=cid, quiz_tokenization=WHOLE_TEXT,
                                extra_sha256=hashlib.sha256("\n".join(added).encode()).hexdigest(),
                                tokenizer_sha256=hashlib.sha256(model_file.read_bytes()).hexdigest(),
                                validation_loss=value), checkpoint)
    selected, tokenizer, _ = open_model(checkpoint, model_file)
    print("AHA_FOUNDATION " + json.dumps(dict(preset=preset, rate=rate, mode=mode,
          added=len(added), tokens=trained, validation=history,
          norwegian=evaluate_pairs(selected, tokenizer), relations=probe(selected, tokenizer, 2))))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(Path(folder), sys.argv[1], float(sys.argv[2]), sys.argv[3])
