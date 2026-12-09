"""Freeze reviewed AHA records into a versioned training/evaluation package."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from collections import Counter

from knowledge import build, read_jsonl

SPLITS = ("train", "validation", "test")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def freeze(inputs, out, demo=False):
    out = Path(out)
    if out.exists():
        raise ValueError("Output already exists")
    if not inputs:
        raise ValueError("At least one reviewed input required")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        snapshots, inventory, input_hashes = [], [], set()
        for i, path in enumerate(inputs):
            raw = Path(path).read_bytes()
            sha = digest(raw)
            if sha in input_hashes:
                raise ValueError("Duplicate input file")
            input_hashes.add(sha)
            snapshot = work / f"input-{i}.jsonl"
            snapshot.write_bytes(raw)
            rows = list(read_jsonl(snapshot))
            if not rows:
                raise ValueError("Empty input file")
            for row in rows:
                host = urlparse(row["source"]["url"]).hostname
                if not demo and (host == "invalid" or host.endswith(".invalid")
                                 or not row.get("canonical_fact_ids")):
                    raise ValueError("Production requires real source URLs and reviewed fact IDs")
            inventory.append({"sha256": sha, "records": len(rows)})
            snapshots.append((sha, snapshot))
        # Sort snapshots so deduplication and output are deterministic for input permutations.
        report = build([p for _, p in sorted(snapshots)], work / "built")
        built = work / "built"
        data = {s: [json.loads(line) for line in
                    (built / (s+".jsonl")).read_text(encoding="utf-8").splitlines()]
                for s in SPLITS}
        if any(not rows for rows in data.values()):
            raise ValueError("All three splits need at least one record")
        owners = {}
        for split, rows in data.items():
            for row in rows:
                if row["split"] != split:
                    raise ValueError("Unexpected split label")
                for key in [("group", row["group_id"]), ("text", row["fingerprint"]),
                            ("id", row["id"])] + [
                        ("fact", f) for f in row.get("canonical_fact_ids", [])]:
                    if owners.setdefault(key, split) != split:
                        raise ValueError(f"Cross-split overlap: {key[0]}")
        # Training code receives only train/validation, never test answers or search.
        payload = {}
        for split, rows in data.items():
            folder = "evaluation" if split == "test" else "trainer"
            payload[f"{folder}/{split}.jsonl"] = (
                "".join(json.dumps(r, ensure_ascii=False, sort_keys=True)+"\n"
                        for r in rows).encode("utf-8"))
        for name, folder in (("exam.jsonl", "evaluation"), ("search.jsonl", "retrieval")):
            payload[f"{folder}/{name}"] = (built/name).read_bytes()
        if not demo and not (built/"exam.jsonl").read_bytes().strip():
            raise ValueError("Production package needs held-out quiz questions")
        manifest = {
            "format": "aha-corpus-v1", "mode": "demo" if demo else "reviewed",
            "inputs": sorted(inventory, key=lambda v: v["sha256"]),
            "report": report,
            "splits": {s: {"records": len(rows),
                           "groups": len({r["group_id"] for r in rows}),
                           "characters": sum(len(r["text"]) for r in rows),
                           "kinds": dict(Counter(r["kind"] for r in rows))}
                       for s, rows in data.items()},
            "files": {name: {"sha256": digest(raw), "bytes": len(raw)}
                      for name, raw in sorted(payload.items())},
        }
        manifest_bytes = (json.dumps(manifest, ensure_ascii=False, sort_keys=True,
                                     indent=2)+"\n").encode("utf-8")
        corpus_id = digest(manifest_bytes)
        out.mkdir(parents=True, exist_ok=False)
        for name, raw in payload.items():
            path = out/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        (out/"manifest.json").write_bytes(manifest_bytes)
        (out/"manifest.sha256").write_text(corpus_id+"\n", encoding="ascii")
        return {"corpus_id": corpus_id, **manifest}


def verify(root):
    root = Path(root)
    raw = (root/"manifest.json").read_bytes()
    if digest(raw) != (root/"manifest.sha256").read_text(encoding="ascii").strip():
        raise ValueError("Manifest checksum mismatch")
    manifest = json.loads(raw)
    required = {"trainer/train.jsonl", "trainer/validation.jsonl",
                "evaluation/test.jsonl", "evaluation/exam.jsonl",
                "retrieval/search.jsonl"}
    if manifest["format"] != "aha-corpus-v1" or set(manifest["files"]) != required:
        raise ValueError("Unsupported corpus package")
    for name, info in manifest["files"].items():
        raw = (root/name).read_bytes()
        if len(raw) != info["bytes"] or digest(raw) != info["sha256"]:
            raise ValueError(f"Corpus file checksum mismatch: {name}")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("inputs", nargs="+", type=Path)
    f.add_argument("--out", required=True, type=Path)
    f.add_argument("--demo", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("root", type=Path)
    args = parser.parse_args()
    result = freeze(args.inputs, args.out, args.demo) if args.cmd == "freeze" else verify(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
