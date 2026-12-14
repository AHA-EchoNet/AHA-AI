"""Offline evaluation. Only requests cross the model boundary."""
import hashlib
import json
import sys
from pathlib import Path

raw = Path(__file__).with_name("bank.json").read_bytes()
bank = json.loads(raw)
version = hashlib.sha256(raw).hexdigest()


def cases():
    for i, (world, skill, question, options, key, *evidence) in enumerate(bank):
        sources, refs = evidence or [{}, []]
        if not (type(key) is int and 0 <= key < len(options)
                and len(set(options)) == len(options) and set(refs) <= sources.keys()):
            raise ValueError(i)
        request = dict(schema="aha/1", id=str(i), world=world, question=question,
                       mode="grounded" if sources else "closed",
                       options=options, sources=sources)
        yield request, skill, options[key], sorted(refs)


def score(rows):
    expected = list(cases())
    replies = {}
    for row in rows:
        if (set(row) != {"schema", "id", "answer", "refs"}
                or row["schema"] != "aha/1" or row["id"] in replies
                or not isinstance(row["answer"], str)
                or not isinstance(row["refs"], list)
                or not all(isinstance(x, str) for x in row["refs"])):
            raise ValueError("Invalid or repeated response")
        replies[row["id"]] = row
    if replies.keys() != {q["id"] for q, *_ in expected}:
        raise ValueError("Missing or unknown IDs")
    report = {"bank_sha256": version, "failures": []}
    for i, (q, skill, answer, refs) in enumerate(expected):
        r = replies[q["id"]]
        ok = r["answer"] == answer and sorted(r["refs"]) == refs
        if not ok:
            report["failures"].append(q["id"])
        for group in (q["mode"], skill):
            counts = report.setdefault(group, [0, 0])
            counts[0] += int(ok)
            counts[1] += 1
        if i % 2:
            if previous_skill != skill:
                raise ValueError("Broken pair")
            report.setdefault("pairs", [0, 0])[0] += int(previous and ok)
            report["pairs"][1] += 1
        previous, previous_skill = ok, skill
    if len(expected) % 2:
        raise ValueError("Incomplete pair")
    return report


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        for q, *_ in cases():
            print(json.dumps(q, ensure_ascii=False))
    elif sys.argv[1:] == ["score"]:
        print(json.dumps(score(map(json.loads, sys.stdin)), ensure_ascii=False))
    else:
        sys.exit("Use export or score")
