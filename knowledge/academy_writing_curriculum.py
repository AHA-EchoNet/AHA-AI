"""Validate a bounded synthetic writing curriculum without authorizing training."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from academy_writing_intake import CATEGORIES, fingerprint

FIXTURE = Path(__file__).parent / "examples" / "academy-writing-curriculum-3.0.json"
FIELDS = {"id", "split", "category", "group", "genre", "brief", "before", "after",
          "feedback", "lesson", "required_after", "training_approved"}


def validate(data, *, train_per_category=2):
    if type(train_per_category) is not int or train_per_category not in (2, 4):
        raise ValueError("Unsupported curriculum size")
    if (not isinstance(data, dict) or set(data) != {"format", "mode", "status",
            "training_authorized", "independent_evaluation", "examples"}
            or data["format"] != "aha-writing-curriculum-v1"
            or data["mode"] != "synthetic"
            or data["status"] != "development_authored_pending_review"
            or data["training_authorized"] is not False
            or data["independent_evaluation"] is not False):
        raise ValueError("Synthetic pending curriculum required")
    rows = data["examples"]
    if not isinstance(rows, list) or len(rows) != (train_per_category + 1) * len(CATEGORIES):
        raise ValueError("Unexpected authored exercise count")
    ids, groups, texts = set(), set(), set()
    coverage = Counter()
    for r in rows:
        if (not isinstance(r, dict) or set(r) != FIELDS
                or r["training_approved"] is not False
                or any(not isinstance(r[k], str) or not r[k].strip() or len(r[k]) > 4000
                       for k in FIELDS - {"training_approved"})
                or r["split"] not in {"train", "holdout"} or r["category"] not in CATEGORIES
                or r["before"] == r["after"] or r["required_after"] not in r["after"]):
            raise ValueError("Invalid writing exercise")
        if r["id"] in ids or r["group"] in groups:
            raise ValueError("Repeated exercise or source group")
        ids.add(r["id"])
        groups.add(r["group"])
        for value in (r["brief"], r["before"], r["after"]):
            f = fingerprint(" ".join(value.casefold().split()))
            if f in texts:
                raise ValueError("Duplicate text across exercises")
            texts.add(f)
        coverage[r["split"], r["category"]] += 1
    if coverage != Counter({(s,c):n for s,n in (("train",train_per_category),("holdout",1)) for c in CATEGORIES}):
        raise ValueError("Unbalanced category coverage")
    return rows


def partition(data):
    rows = validate(data)
    # Holdout texts must not be supplied to future training or prompt selection.
    return {s: [dict(r) for r in rows if r["split"] == s] for s in ("train", "holdout")}


def report(raw):
    data = json.loads(raw.decode("utf-8"))
    parts = partition(data)
    return {"format": "aha-writing-curriculum-report-v1",
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "counts": {s: len(rows) for s,rows in parts.items()},
            "category_counts": {s: dict(Counter(r["category"] for r in rows))
                                for s,rows in parts.items()},
            "training_approved": 0, "training_started": False,
            "independent_evaluation": False,
            "holdout_is_development_authored": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-demo", action="store_true", required=True)
    args = parser.parse_args()
    print(json.dumps(report(FIXTURE.read_bytes()), ensure_ascii=False, sort_keys=True))
