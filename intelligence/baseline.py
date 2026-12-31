"""Run against the pinned Micro checkout. No retrieval or memory calls."""
import hashlib
import json
from pathlib import Path
import sys

import torch
from generate import open_model
from train import train
from aha_tokenizer import BOS, EOS


@torch.no_grad()
def predict(model, tok, q):
    if q["mode"] != "closed" or q["sources"] or q["schema"] != "aha/1":
        raise ValueError("Expected closed request")
    prefix = [BOS] + tok.encode("Spørsmål: " + q["question"] + "\nSvar:")
    if len(prefix) > model.config["block"]:
        raise ValueError("Question exceeds context")
    scores = []
    for option in q["options"]:
        tokens = prefix.copy()
        values = []
        for t in tok.encode(" " + option) + [EOS]:
            if len(tokens) > model.config["block"]:
                raise ValueError("Answer exceeds context")
            logits = model(torch.tensor([tokens]))[0, -1]
            values.append(logits.log_softmax(0)[t].item())
            tokens.append(t)
        scores.append(sum(values) / len(values))
    best = scores.index(max(scores))
    return dict(id=q["id"], answer=q["options"][best], scores=scores)


def run(root):
    torch.set_num_threads(1)
    questions = [json.loads(line) for line in sys.stdin]
    for seed in (42, 43, 44):
        out = root / str(seed)
        tokenizer = root / "tok.json"
        report = train(root/"corpus", tokenizer, out, steps=150, batch_size=8,
                       seed=seed, allow_demo=True, preset="wide-long")
        checkpoint = out/"micro-best.pt"
        digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
        if digest != report["best_checkpoint_sha256"]:
            raise ValueError("Weight checksum mismatch")
        model, tok, meta = open_model(checkpoint, tokenizer)
        result = dict(seed=seed, sha256=digest, corpus=meta["corpus_id"],
                      step=report["best_validation_step"],
                      predictions=[predict(model, tok, q) for q in questions])
        (root/f"result-{seed}.json").write_text(json.dumps(result))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
