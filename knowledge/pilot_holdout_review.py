"""Separate private human review of independent evaluation candidates.

No trainer input, automatic clearance, or model selection. A receipt records
attestations, not independent verification of their factual or legal truth.
"""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

from literature_intake import write_private
from pilot_holdout import prepare_holdout, collect_candidates
from pilot_rights_registry import load_pilot, archive_revisions, fingerprint, is_sha, parse_date

CHECKS = ("identity", "quality", "privacy", "evaluation_rights", "bokmal", "independence")
MIN_RECORDS = 20
MIN_GROUPS = 3


def prepare_review(plan):
    return dict(format="aha-private-holdout-review-v1", plan_sha256=fingerprint(plan),
                rows=[dict(id=r["id"], decision="pending", reviewer="", reason="",
                           basis="", evidence_url="", evidence_sha256="", reviewed_on="",
                           valid_until="", checks=dict.fromkeys(CHECKS, False))
                      for r in plan["rows"]])


def verify_review(plan, review, *, today=None, training_reviewers=()):
    today = today or date.today()
    base = prepare_review(plan)
    if set(review) != set(base) or any(review[k] != base[k] for k in base if k != "rows"):
        raise ValueError("Changed holdout plan")
    if not isinstance(review["rows"], list) or len(review["rows"]) != len(base["rows"]):
        raise ValueError("Incomplete holdout review")
    expected = {r["id"]: r for r in plan["rows"]}
    training_names = {name.strip().casefold() for name in training_reviewers}
    accepted = []
    counts = Counter()
    groups = set()
    sources = Counter()
    for row in review["rows"]:
        original = expected.pop(row["id"], None)
        if original is None or set(row) != set(base["rows"][0]):
            raise ValueError("Repeated or unknown evaluation identity")
        if row["decision"] not in ("pending", "reject", "accept"):
            raise ValueError("Unknown evaluation decision")
        if set(row["checks"]) != set(CHECKS) or any(type(v) is not bool for v in row["checks"].values()):
            raise ValueError("Invalid evaluation checks")
        for k in ("reviewer", "reason", "basis", "evidence_url", "evidence_sha256", "reviewed_on", "valid_until"):
            if not isinstance(row[k], str):
                raise ValueError("Invalid attestation")
        if row["decision"] != "pending" and not row["reviewer"].strip():
            raise ValueError("Reviewer required")
        if row["decision"] == "reject" and not row["reason"].strip():
            raise ValueError("Rejection reason required")
        counts[row["decision"]] += 1
        if row["decision"] != "accept":
            continue
        if row["reviewer"].strip().casefold() in training_names:
            raise ValueError("Evaluation reviewer overlaps recorded training reviewers")
        if not all(row["checks"].values()) or not row["basis"].strip() or not is_sha(row["evidence_sha256"]):
            raise ValueError("Incomplete evaluation rights or review")
        url = urlsplit(row["evidence_url"])
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("HTTPS evaluation evidence required")
        checked = parse_date(row["reviewed_on"])
        if checked > today:
            raise ValueError("Future evaluation review")
        if row["valid_until"] and parse_date(row["valid_until"]) < today:
            raise ValueError("Expired evaluation permission")
        item = original["item"]
        groups.add((item["source"], item["group"]))
        sources[item["source"]] += 1
        accepted.append(dict(id=row["id"], decision_sha256=fingerprint(row)))
    if expected:
        raise ValueError("Missing review identities")
    blockers = []
    if len(accepted) < MIN_RECORDS:
        blockers.append("evaluation_records_below_minimum")
    if len(groups) < MIN_GROUPS:
        blockers.append("evaluation_groups_below_minimum")
    if len(sources) < 2:
        blockers.append("evaluation_source_diversity_below_minimum")
    return dict(format="aha-private-holdout-receipt-v1", plan_sha256=base["plan_sha256"],
                review_sha256=fingerprint(sorted(review["rows"], key=lambda r:r["id"])),
                decisions=dict(counts), accepted=sorted(accepted, key=lambda r:r["id"]),
                groups=len(groups), sources=dict(sources), blockers=blockers,
                recorded_review_thresholds_met=not blockers,
                independent_verification=False, training_authorized=False,
                training_started=False, production_ready=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("holdout", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare-review", type=Path)
    mode.add_argument("--verify-review", type=Path)
    p.add_argument("--training-review", type=Path)
    p.add_argument("--private-receipt", type=Path)
    a = p.parse_args()
    try:
        pilot, revisions = load_pilot(a.folder)
        plan = json.loads(a.holdout.read_text(encoding="utf-8"))
        expected = prepare_holdout(pilot, collect_candidates(a.folder), revisions,
                                  **plan["quotas"])
        if expected != plan or archive_revisions(a.folder) != revisions:
            raise ValueError("Holdout archive or candidate plan mismatch")
        if a.prepare_review:
            if a.training_review or a.private_receipt:
                raise ValueError("Verification arguments require verify mode")
            write_private(a.prepare_review, json.dumps(prepare_review(plan), ensure_ascii=False, indent=2) + "\n")
            result = dict(candidates=len(plan["rows"]), accepted=0, training_started=False)
        else:
            if not a.training_review or not a.private_receipt:
                raise ValueError("Training review and private receipt required")
            from pilot_decisions import reconcile
            training = json.loads(a.training_review.read_text(encoding="utf-8"))
            reconcile(pilot, training)
            reviewers = [r["reviewer"] for r in training if r["decision"] == "accept"]
            receipt = verify_review(plan, json.loads(a.verify_review.read_text(encoding="utf-8")),
                                    training_reviewers=reviewers)
            write_private(a.private_receipt, json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
            result = {k:v for k,v in receipt.items() if k not in ("accepted", "plan_sha256", "review_sha256")}
            result["accepted"] = len(receipt["accepted"])
        print("AHA_HOLDOUT_REVIEW " + json.dumps(result, sort_keys=True))
    except Exception as exc:
        print("Holdout review failed: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
