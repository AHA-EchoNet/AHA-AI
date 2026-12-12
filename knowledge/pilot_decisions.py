"""Reconcile private per-item decisions against a freshly rebuilt inventory."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from knowledge import split_for
from literature_intake import write_private

CHECKS = ("quality", "privacy", "rights", "bokmal")
DECISIONS = ("pending", "reject", "accept")


def prepare(items):
    return [{"item": item, "decision": "pending", "reviewer": "", "rights_basis": "",
             "reason": "", "checks": dict.fromkeys(CHECKS, False)} for item in items]


def reconcile(items, reviewed):
    if not isinstance(reviewed, list) or len(items) != len(reviewed):
        raise ValueError("Incomplete review")
    expected = {item["sha256"]: item for item in items}
    if len(expected) != len(items):
        raise ValueError("Ambiguous inventory")
    fields = set(prepare([{}])[0])
    decisions = []
    for row in reviewed:
        if set(row) != fields or row["decision"] not in DECISIONS:
            raise ValueError("Unexpected decision fields")
        item = row["item"]
        if expected.pop(item["sha256"], None) != item:
            raise ValueError("Unknown, altered or repeated item")
        if split_for(item["group"]) != item["split"] or item["split"] not in ("train", "validation"):
            raise ValueError("Invalid group")
        checks = row["checks"]
        if set(checks) != set(CHECKS) or not all(type(value) is bool for value in checks.values()):
            raise ValueError("Invalid checks")
        for key in ("reason", "reviewer", "rights_basis"):
            if not isinstance(row[key], str):
                raise ValueError("Invalid review field")
        if row["decision"] != "pending" and not row["reviewer"].strip():
            raise ValueError("Reviewer required")
        if row["decision"] == "reject" or (item["flags"] and row["decision"] == "accept"):
            if not row["reason"].strip():
                raise ValueError("Reason required")
        if row["decision"] == "accept" and (not all(checks.values()) or not row["rights_basis"].strip()):
            raise ValueError("Incomplete review")
        evidence = json.dumps(row, ensure_ascii=False, sort_keys=True).encode()
        decisions.append(dict(sha256=item["sha256"], source=item["source"], split=item["split"],
                              decision=row["decision"], decision_sha256=hashlib.sha256(evidence).hexdigest()))
    return {"decisions": decisions, "training_started": False, "corpus_created": False}


def main():
    from pilot_triage import collect
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    selected, flagged, _ = collect(args.folder)
    result = reconcile(flagged + selected, json.loads(args.review.read_text(encoding="utf-8")))
    write_private(args.out, json.dumps(result, indent=2))
    print(json.dumps({d: sum(r["decision"] == d for r in result["decisions"]) for d in DECISIONS}))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Review failed: " + type(exc).__name__)
