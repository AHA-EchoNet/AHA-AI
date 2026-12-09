"""Controlled dialectical classification fine-tuning, synthetic only.

Uses the existing Micro model and explicit binary answer objective. The
development benchmark is evaluated only after fixed training, not optimized.
No external models, private data or canonical writes.
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

from dialectical_probe import CORPUS, prompt_for, probe

TRAINING = CORPUS.with_name("dialectical-training-cases.json")


def load_cases():
    data = json.loads(TRAINING.read_text(encoding="utf-8"))
    benchmark = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
    if data["format"] != "aha-dialectical-training-v1" or data["mode"] != "synthetic":
        raise ValueError("Synthetic training corpus required")
    cases = data["cases"]
    ids = set()
    claims = set()
    for c in cases + benchmark:
        if c["id"] in ids:
            raise ValueError("Duplicate case ID")
        ids.add(c["id"])
        if type(c["worth_review"]) is not bool:
            raise ValueError("Invalid label")
        for side in ("prior", "incoming"):
            claim = c[side]["claim"].strip().casefold()
            if not claim or claim in claims:
                raise ValueError("Duplicate or missing claim")
            claims.add(claim)
    train = [c for c in cases if c["split"] == "train"]
    validation = [c for c in cases if c["split"] == "validation"]
    if len(train) + len(validation) != len(cases):
        raise ValueError("Unexpected split")
    for split in (train, validation):
        if not split or sum(c["worth_review"] for c in split) * 2 != len(split):
            raise ValueError("Both splits must be balanced")
    return train, validation, benchmark


def examples(cases, encode, context):
    rows = []
    for c in cases:
        for source_aware in (False, True):
            for flip in (False, True):
                ids = encode(prompt_for(c, flip, source_aware))
                if not ids or len(ids) + 4 > context:
                    raise ValueError("Training example exceeds context; no truncation")
                target = 1 if c["worth_review"] == flip else 0
                rows.append((ids, target))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("tokenizer", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--steps", type=int, default=100)
    a = p.parse_args()
    if not 1 <= a.steps <= 300 or a.out.exists():
        raise ValueError("Choose 1..300 steps and a new output")
    import torch
    from torch.nn import functional as F
    from generate import open_model
    from aha_tokenizer import BOS, PAD
    torch.set_num_threads(2)
    torch.manual_seed(42)
    rng = random.Random(42)
    model, tok, meta = open_model(a.checkpoint, a.tokenizer)
    if meta["mode"] != "demo":
        raise ValueError("Synthetic checkpoint required")
    train, validation, benchmark = load_cases()
    block = model.config["block"]
    encode = lambda s: [BOS] + tok.encode(s)
    choices = [tok.encode("A"), tok.encode("B")]
    if any(len(c) != 1 for c in choices) or choices[0] == choices[1]:
        raise ValueError("Expected separate one-token choices")
    choice_ids = [c[0] for c in choices]
    training = examples(train, encode, block)
    examples(validation, encode, block)

    def logits(rows):
        lengths = [len(ids) for ids, _ in rows]
        x = torch.tensor([ids + [PAD] * (max(lengths)-len(ids)) for ids, _ in rows], dtype=torch.long)
        last = model(x)[torch.arange(len(rows)), torch.tensor(lengths)-1]
        return last[:, choice_ids]

    def evaluate(cases):
        model.eval()
        @torch.no_grad()
        def predict(prompt):
            scores = logits([(encode(prompt), 0)])[0]
            if not torch.isfinite(scores).all() or scores[0] == scores[1]:
                answer = ""
            else:
                answer = "AB"[int(scores.argmax())]
            return {"continuation": answer, "valid_utf8": True}
        return probe(cases, predict, lambda s: len(encode(s)), block)["summaries"]

    validation_before = evaluate(validation)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0003)
    losses = []
    for step in range(a.steps):
        model.train()
        batch = rng.sample(training, 4)
        targets = torch.tensor([target for _, target in batch], dtype=torch.long)
        optimizer.zero_grad(set_to_none=True)
        loss = F.cross_entropy(logits(batch), targets)
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        losses.append(float(loss.detach()))

    result = {
        "format": "aha-dialectical-finetune-v1", "mode": "synthetic",
        "training_cases": len(train), "validation_cases": len(validation),
        "training_examples": len(training), "steps": a.steps, "seed": 42,
        "training_sha256": hashlib.sha256(TRAINING.read_bytes()).hexdigest(),
        "base_checkpoint_sha256": hashlib.sha256(a.checkpoint.read_bytes()).hexdigest(),
        "context_tokens": block, "validation_before": validation_before,
        "validation_after": evaluate(validation), "development_benchmark_after": evaluate(benchmark),
        "mean_first_ten_loss": sum(losses[:10])/len(losses[:10]),
        "mean_last_ten_loss": sum(losses[-10:])/len(losses[-10:]),
        "objective": "two-choice-logits-only", "independent_holdout_verified": False,
        "semantic_synthesis_verified": False, "external_model_calls": 0,
        "canonical_write": False
    }
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("DIALECTICAL_FINETUNE " + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
