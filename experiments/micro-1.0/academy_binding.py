"""Synthetic relation binding with independent selection and final probes."""
import json
import random
import sys
import tempfile
from pathlib import Path

import torch
from torch.nn import functional as F

from academy_balance import answer_batch, held_out, language_pair
from academy_curriculum import TRAIN, examples, transfer
from academy_curriculum import assemble, evaluate_pairs, fit, open_model, train
from train import PAD, batch, checked_trainer_rows, total_loss, training_parts, PROMPT_BOUNDARY, windows


NAMES = ["Mia Tom Liv Roy Ida Kim Siv Tor", "Eli Kai Ada Per", "Eva Jon Lea Jan"]
# Different facts, vocabulary and question wording in validation and final evaluation.
DOMAINS = {
    "place": (
        ["Moss Alta Oslo Bodø Skien Asker", "Ås Ski Voss Mo", "Hamar Bergen Molde Drammen"],
        ["{} dro til {}.", "{} reiste til {}.", "{} besøkte {}."],
        ["Hvor dro {}?", "Hvor reiste {}?", "Hvilket sted besøkte {}?"]),
    "event": (
        ["møte fest kurs valg kamp tur", "dans show bryllup debatt", "konsert løp teater seminar"],
        ["{} var på {}.", "{} deltok på {}.", "{} gikk på {}."],
        ["Hva var {} på?", "Hva deltok {} på?", "Hva slags arrangement gikk {} på?"]),
    "cause": (
        ["regn vind snø is kø kulde", "streik flom uvær tåke", "storm ras frost veiarbeid"],
        ["{} stoppet på grunn av {}.", "{} ble forsinket av {}.", "{} ventet på grunn av {}."],
        ["Hvorfor stoppet {}?", "Hva forsinket {}?", "Hva var grunnen til at {} ventet?"]),
}


def cases(rng, domain, split):
    values, statements, questions = DOMAINS[domain]
    people = rng.sample(NAMES[split].split(), 2)
    answers = rng.sample(values[split].split(), 2)
    variant = rng.randrange(3) if split == 0 else split + 2
    statement = statements[0 if split == 0 else split]
    question = questions[0 if split == 0 else split]
    if variant == 1:
        question = "Svar kort. " + question
    elif variant == 2:
        question = "Les opplysningene. " + question
    context = " ".join(statement.format(person, answer) for person, answer in zip(people, answers))
    return [(context + " " + question.format(person), answer)
            for person in people for answer in answers]


def margins(model, tok, items):
    x, y = answer_batch(tok, items)
    loss = F.cross_entropy(model(x).transpose(1, 2), y, ignore_index=PAD, reduction="none")
    scores = -(loss.sum(1) / (y != PAD).sum(1)).view(-1, 2, 2)
    return torch.stack((scores[:, 0, 0] - scores[:, 0, 1],
                        scores[:, 1, 1] - scores[:, 1, 0]), dim=1)


@torch.no_grad()
def probe(model, tok, split):
    model.eval()
    rng = random.Random(340 + split)
    results = {}
    for domain in DOMAINS:
        pairs = set()
        while len(pairs) < 24:
            pairs.add(tuple(cases(rng, domain, split)))
        rows = [item for pair in sorted(pairs) for item in pair]
        scores = torch.cat([margins(model, tok, rows[i:i+16]) for i in range(0, len(rows), 16)])
        results[domain] = dict(correct=int((scores > 0).sum()), both=int((scores > 0).all(1).sum()),
                               loss=float(F.softplus(-scores).mean()))
    return results


def retention(model, tok):
    return dict(norwegian=evaluate_pairs(model, tok), old_tasks=held_out(model, tok),
                digits=transfer(model, tok, [128, 512]))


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
    template = torch.load(out / "micro.pt", map_location="cpu", weights_only=True)
    best = None
    checkpoint = folder / "selected.pt"
    history = []
    baseline = retention(model, tok)
    for step in range(2501):
        if step % 500 == 0:
            validation = probe(model, tok, 1)
            score = sum(v["loss"] for v in validation.values())
            history.append([step, score])
            if best is None or score < best:
                best = score
                torch.save({**template, "state_dict": model.state_dict(), "step": step,
                            "validation_loss": score / len(DOMAINS)}, checkpoint)
        if step == 2500:
            break
        model.train()
        optimizer.zero_grad(set_to_none=True)
        task = step % 10
        if task < 6:
            items = cases(rng, list(DOMAINS)[task % 3], 0)
            loss = F.softplus(-margins(model, tok, items)).mean()
        else:
            if task == 6:
                x, y = batch(rng.choices(practice, k=2))
            elif task == 7:
                digits = rng.sample(range(48, 58), 2)
                x = examples(tok, rng.choice(TRAIN), 128, digits)
                y = torch.full_like(x, PAD)
                y[:, -1] = torch.tensor(digits)
            else:
                x, y = answer_batch(tok, language_pair(task, rng))
            loss = total_loss(model, x, y) / (y != PAD).sum()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
        optimizer.step()
    selected, _, _ = open_model(checkpoint, tokenizer)
    winner = torch.load(checkpoint, map_location="cpu", weights_only=True)["step"]
    original, _, _ = open_model(out / "micro.pt", tokenizer)
    print("AHA_BINDING " + json.dumps(dict(seed=seed, selected=winner, history=history,
          initial=probe(original, tok, 2), final=probe(model, tok, 2),
          chosen=probe(selected, tok, 2), before=baseline, after=retention(selected, tok),
          last_retention=retention(model, tok), familiar=probe(model, tok, 0))))
    destination = Path("synthetic-checkpoint")
    destination.mkdir()
    for file in (checkpoint, tokenizer):
        file.replace(destination / file.name)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=".") as folder:
        run(Path(folder), int(sys.argv[1]))
