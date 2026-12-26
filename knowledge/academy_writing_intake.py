"""Stage writing-engine revisions for private Academy review, never training."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from literature_intake import write_private

MAX_BYTES = 16_000_000
CATEGORIES = {"precision", "voice", "originality", "composition", "rhythm",
              "genre", "sources", "integrity"}
ORIGINS = {"human", "ai_assisted", "synthetic"}
METHODS = {f"M{i:02}" for i in range(1, 16)}
CORE = {"M01", "M02", "M14", "M15"}
PENDING = "candidate_requires_independent_review"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fingerprint(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8"))


def require(condition):
    if not condition:
        raise ValueError("Invalid or unreviewable writing candidate")


def string(value, limit):
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= limit)
    return value.strip()


def exact(obj, fields):
    require(isinstance(obj, dict) and set(obj) == set(fields))


def stage(raw):
    require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_BYTES)
    data = json.loads(raw.decode("utf-8"))
    exact(data, ("schema", "records", "trainingAuthorized", "storage"))
    require(data["schema"] == "aha.skrivetrening.library.v1"
            and data["trainingAuthorized"] is False and data["storage"] == "session_only")
    records = data["records"]
    require(isinstance(records, list) and 1 <= len(records) <= 50)
    queue, seen = [], set()
    for record in records:
        exact(record, ("schema", "candidate", "category", "lesson", "status",
                       "trainingAuthorized"))
        require(record["schema"] == "aha.skrivetrening.record.v1"
                and record["status"] == PENDING
                and record["trainingAuthorized"] is False)
        category = record["category"]
        require(isinstance(category, str) and category in CATEGORIES)
        string(record["lesson"], 4000)
        c = record["candidate"]
        exact(c, ("schema", "genre", "methods", "before", "after", "feedback",
                  "origin", "attestations", "status", "trainingAuthorized", "exportScope"))
        require(c["schema"] == "aha.skrivetrening.candidate.v1"
                and c["status"] == PENDING and c["trainingAuthorized"] is False
                and c["exportScope"] == "manual_local_only")
        require(c["attestations"] == dict.fromkeys(("rights", "privacy", "review"),
                                                   "self_attested"))
        string(c["genre"], 120)
        before, after = string(c["before"], 160000), string(c["after"], 160000)
        string(c["feedback"], 24000)
        require(before != after and isinstance(c["origin"], str) and c["origin"] in ORIGINS)
        methods = c["methods"]
        require(isinstance(methods, list) and all(isinstance(m, str) for m in methods)
                and len(methods) == len(set(methods)) and CORE <= set(methods) <= METHODS)
        pair = fingerprint([before, after])
        require(pair not in seen)
        seen.add(pair)
        queue.append(dict(candidate_sha256=fingerprint(record), revision_pair_sha256=pair,
                          category=category, origin=c["origin"], methods=methods,
                          status="pending_independent_review",
                          permissions=dict.fromkeys(("training", "redistribution", "public_content"), "pending"),
                          privacy_review="pending", editorial_review="pending",
                          split="unassigned", training_approved=False))
    return dict(format="aha-academy-writing-review-queue-v1", source_sha256=digest(raw),
                candidates=queue, candidate_count=len(queue),
                by_category=dict(Counter(r["category"] for r in queue)),
                training_approved=0, canonical_write=False, training_started=False,
                metadata_only=True, independent_verification=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("library", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--confirm-local-review", action="store_true", required=True)
    a = p.parse_args()
    try:
        source = a.library.expanduser().resolve()
        require(not any((d / ".git").exists() for d in source.parents))
        with source.open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
        result = stage(raw)
        write_private(a.out, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({"candidates": result["candidate_count"], "training_approved": 0,
                          "metadata_only": True}))
    except Exception as exc:
        print("Writing intake blocked: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
