"""Freeze reviewed AHA records into a versioned training/evaluation package."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from collections import Counter

from knowledge import build, read_jsonl, collect_records, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH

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


def freeze_local_retrieval(inputs,out):
    """Retrieval-only immutable package: deliberately no trainer or exam files.

    Reuse canonical normalization and exact-text/fact deduplication, not the
    trainer split machinery. Only explicit local factual/rights review admits
    a record. The caller must never treat this scope as training permission.
    """
    out=Path(out)
    if out.exists() or not inputs: raise ValueError("Expected new output and reviewed retrieval inputs")
    inventory=[]
    with tempfile.TemporaryDirectory() as temp:
        snapshots=[]; hashes=set()
        for i,path in enumerate(inputs):
            raw=Path(path).read_bytes(); sha=digest(raw)
            if sha in hashes: raise ValueError("Duplicate retrieval input")
            hashes.add(sha)
            snap=Path(temp)/f"input-{i}.jsonl";snap.write_bytes(raw)
            rows=list(read_jsonl(snap,local_retrieval=True))
            if not rows: raise ValueError("Empty retrieval input")
            for row in rows:
                host=urlparse(row["source"]["url"]).hostname
                if host=="invalid" or host.endswith(".invalid"):
                    raise ValueError("Local reviewed retrieval requires genuine source URLs")
            inventory.append({"sha256":sha,"records":len(rows)})
            snapshots.append((sha,snap))
        records,ids,facts=collect_records([p for _,p in sorted(snapshots)],local_retrieval=True)
    data="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records).encode()
    manifest={"format":"aha-local-retrieval-v1","mode":LOCAL_RETRIEVAL_SCOPE,
              "authorization":dict(LOCAL_RETRIEVAL_AUTH),
              "inputs":sorted(inventory,key=lambda v:v["sha256"]),
              "report":{"records":len(records),"duplicates_removed":len(ids)-len(records),"canonical_facts_checked":len(facts)},
              "files":{"retrieval/search.jsonl":{"sha256":digest(data),"bytes":len(data)}}}
    raw=(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    corpus_id=digest(raw)
    out.mkdir(parents=True,exist_ok=False,mode=0o700)
    dest=out/"retrieval";dest.mkdir(mode=0o700)
    for path,payload in ((dest/"search.jsonl",data),(out/"manifest.json",raw),(out/"manifest.sha256",(corpus_id+"\n").encode())):
        with path.open("xb") as f: f.write(payload)
        path.chmod(0o600)
    return {"corpus_id":corpus_id,**manifest}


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
