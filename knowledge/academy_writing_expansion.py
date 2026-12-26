"""Extend the existing synthetic writing curriculum without changing 3.0."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from academy_writing_curriculum import FIXTURE, validate
from academy_writing_intake import fingerprint

EXPANSION = Path(__file__).parent / "examples" / "academy-writing-curriculum-3.1.json"
BASE_BLOB = "ac12288cd9dc4f3bc8be8548fffdc8df663ae06b"


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def combine(base_raw, expansion_raw):
    if git_blob(base_raw) != BASE_BLOB:
        raise ValueError("Original curriculum changed")
    original = validate(json.loads(base_raw.decode("utf-8")))
    added = validate(json.loads(expansion_raw.decode("utf-8")))
    all_rows = original + added
    if len({r["id"] for r in all_rows}) != len(all_rows) or len({r["group"] for r in all_rows}) != len(all_rows):
        raise ValueError("Cross-version group or identifier overlap")
    seen = set()
    for row in all_rows:
        for key in ("brief", "before", "after"):
            digest = fingerprint(" ".join(row[key].casefold().split()))
            if digest in seen:
                raise ValueError("Cross-version exact text overlap")
            seen.add(digest)
    return {s: [dict(r) for r in all_rows if r["split"] == s] for s in ("train", "holdout")}


def report(base_raw, expansion_raw):
    parts = combine(base_raw, expansion_raw)
    return dict(format="aha-writing-expansion-report-v1",
                base_sha256=hashlib.sha256(base_raw).hexdigest(),
                expansion_sha256=hashlib.sha256(expansion_raw).hexdigest(),
                counts={s:len(rows) for s,rows in parts.items()},
                by_category={s:dict(Counter(r["category"] for r in rows)) for s,rows in parts.items()},
                original_preserved=True, training_approved=0, training_started=False,
                independent_evaluation=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--allow-demo", action="store_true", required=True)
    p.parse_args()
    print(json.dumps(report(FIXTURE.read_bytes(), EXPANSION.read_bytes()), ensure_ascii=False, sort_keys=True))
