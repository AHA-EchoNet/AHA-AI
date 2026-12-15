"""Reviewed paragraph pairs for the existing Micro yes/no scorer."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from editorial import freeze, scan
from places import fields, normalize, pieces, windows


def digest(data):
    return hashlib.sha256(data).hexdigest()


def protect_holdout(approvals, pairs):
    held = json.loads(Path(__file__).with_name("held67.json").read_text())
    questions = {normalize(p[k]).casefold() for p in held.values() for k in ("yes","no")}
    from compact71 import ITEMS
    questions.update(normalize(q).casefold() for key in held for q in ITEMS[key][1:])
    reserved = {normalize(ITEMS[key][0]).casefold() for key in held}
    for key, pair in pairs.items():
        if approvals[key]["split"] == "train" and (
            key in held or normalize(pair.get("adapted","")).casefold() in reserved or any(normalize(pair[k]).casefold() in questions for k in ("yes","no"))
        ):
            raise ValueError("reserved for evaluation")


def prepare(root, revision, approvals, pairs):
    # Read the same bytes that were reviewed, even if the worktree changes.
    freeze([], revision, {})
    protect_holdout(approvals, pairs)
    def committed(path):
        return subprocess.check_output(["git", "-C", str(root), "show", revision + ":" + path])

    manifest = committed("data/places/manifest.json")
    if manifest != (Path(root)/"data/places/manifest.json").read_bytes():
        raise ValueError("manifest changed")
    rows = {r["id"]: r for r in scan(root)}
    banks = {"train": [], "test": []}
    seen = set()
    report = []
    for key, pair in sorted(pairs.items()):
        row = rows[key]
        approval = approvals[key]
        split = approval["split"]
        if split not in banks or not str(approval.get("reviewer") or "").strip():
            raise ValueError("invalid review")
        raw = committed(row["path"])
        fingerprint = digest(json.dumps(pair, sort_keys=True).encode())
        if digest(raw) != row["sha256"] or approval.get("pair_sha256") != fingerprint:
            raise ValueError("review outdated")
        if not freeze([row], revision, {key: approval}, split=split)["items"]:
            raise ValueError("unapproved item")
        doc = json.loads(raw)
        paragraphs = list(pieces(fields(doc)[pair["field"]]))
        index = pair["index"]
        if doc["id"] != key or type(index) is not int or not 0 <= index < len(paragraphs):
            raise ValueError("invalid paragraph")
        source = paragraphs[index]
        passage = normalize(pair.get("adapted", source))
        if not passage:
            raise ValueError("empty passage")
        signatures = {source.casefold(), *windows(source), passage.casefold(), *windows(passage)}
        for label, name in enumerate(("yes", "no")):
            q = normalize(pair[name])
            if not q.endswith("?") or q.casefold() in signatures:
                raise ValueError("invalid question pair")
            signatures.add(q.casefold())
            banks[split].append((passage + " " + q, label))
        if seen & signatures:
            raise ValueError("duplicate or overlapping material")
        seen.update(signatures)
        report.append(dict(id=key, split=split, sha256=row["sha256"],
                           pair_sha256=fingerprint, reviewer=approval["reviewer"]))
    if not all(banks.values()):
        raise ValueError("both splits required")
    return banks, dict(revision=revision, items=report)


def compare(banks, predict, update, control=None):
    def measure(rows):
        hits = [predict(t) == y for t, y in rows]
        return dict(correct=sum(hits), total=len(hits),
                    pairs=sum(a and b for a,b in zip(hits[::2], hits[1::2])))
    def evaluate():
        result = measure(banks["test"])
        if control is not None:
            result["question_only"] = measure(control)
        return result

    before = evaluate()
    for i in range(0, len(banks["train"]), 8):
        update(banks["train"][i:i+8])
    return dict(before=before, after=evaluate())


def check_context(encoded, block):
    longest = max(len(seq)-1 for options in encoded.values() for seq,_ in options)
    if longest > block:
        raise ValueError(f"Context requires {longest} tokens, limit is {block}")
    return longest


def run(root, review, seed, *, extended=False):
    banks, report = prepare(root, **review)
    control = [(normalize(pair[k]), y)
               for key, pair in sorted(review["pairs"].items())
               if review["approvals"][key]["split"] == "test"
               for y,k in enumerate(("yes","no"))]
    import torch
    from semantic import study
    torch.manual_seed(seed)
    model, tok = study.load(seed)
    if extended:
        from context72 import extend
        extend(model)
    report["context"] = model.config["block"]
    encoded = {t: study.encode(tok,t) for bank in [*banks.values(), control] for t,_ in bank}
    report["max_input"] = check_context(encoded, model.config["block"])
    opt = torch.optim.AdamW(model.parameters(), lr=3e-5)

    def scores(texts):
        out = study.scores(model, [encoded[t] for t in texts])
        if not torch.isfinite(out).all():
            raise ValueError("invalid scores")
        return out

    @torch.no_grad()
    def predict(t):
        model.eval()
        a,b = scores([t])[0].tolist()
        return None if a == b else int(b > a)

    def update(batch):
        model.train()
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(scores([t for t,_ in batch]),
                                                 torch.tensor([y for _,y in batch]))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        opt.step()

    report.update(seed=seed, **compare(banks, predict, update, control))
    return report


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("review", type=Path)
    parser.add_argument("seed", type=int)
    parser.add_argument("--extend-256", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.root, json.loads(args.review.read_text()), args.seed,
                         extended=args.extend_256), indent=2))
