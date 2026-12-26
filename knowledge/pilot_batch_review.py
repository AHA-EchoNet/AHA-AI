"""Plan and reconcile private batch review, without bulk approvals."""
import argparse
from collections import Counter, defaultdict
import hashlib
import hmac
import json
from math import comb
from pathlib import Path
import re
import secrets
import sys

from knowledge import split_for
from literature_intake import write_private
from pilot_decisions import prepare, reconcile
from pilot_quality_audit import SOURCES, audit, digest

VERSION = "4.3"
SPLITS = ("train", "validation")


def fingerprint(value):
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def sample_size(population, strata=1):
    """Minimum n to detect >=5% defective items with familywise 95% confidence.

    For simple random sampling without replacement, missing all D defects has
    probability C(N-D,n)/C(N,n). Bonferroni uses alpha=1/(20*strata).
    """
    if type(population) is not int or population < 0 or not 1 <= strata <= 6:
        raise ValueError("Invalid population or stratum count")
    if not population:
        return 0
    defects = (population + 19) // 20
    for n in range(1, population + 1):
        if n > population - defects:
            return n
        if 20 * strata * comb(population - defects, n) <= comb(population, n):
            return n
    return population


def make_plan(items, seed):
    items = list(items)
    if not isinstance(seed, str) or not re.fullmatch(r"[a-f0-9]{64}", seed):
        raise ValueError("Invalid private sampling seed")
    by_id = {}
    for item in items:
        key = item["sha256"]
        if (not isinstance(item["text"], str) or key != digest(item["text"])
                or key in by_id or item["source"] not in SOURCES
                or item["split"] not in SPLITS
                or not isinstance(item["group"], str) or not item["group"]
                or split_for(item["group"]) != item["split"]):
            raise ValueError("Invalid or repeated inventory identity")
        by_id[key] = item
    ordered = [by_id[k] for k in sorted(by_id)]
    inventory = fingerprint(ordered)
    rows = audit(ordered)
    buckets = defaultdict(list)
    mandatory = defaultdict(list)
    for row in rows:
        k = (row["source"], row["split"])
        if row["level"] == "green":
            buckets[k].append(row["sha256"])
        else:
            mandatory[k].append((row["level"], row["sha256"]))
    strata_count = max(1, len(buckets))
    key = bytes.fromhex(seed)

    def rank(sha):
        return hmac.new(key, (inventory + ":" + sha).encode("ascii"),
                        hashlib.sha256).digest(), sha

    strata = []
    for source in SOURCES:
        for split in SPLITS:
            k = (source, split)
            green = buckets.get(k, [])
            flagged = mandatory.get(k, [])
            n = sample_size(len(green), strata_count)
            sample = sorted(green, key=rank)[:n]
            red = sorted(sha for level, sha in flagged if level == "red")
            yellow = sorted(sha for level, sha in flagged if level == "yellow")
            strata.append(dict(source=source, split=split, green_population=len(green),
                               red=red, yellow=yellow, sample=sample,
                               green_groups=len({by_id[s]["group"] for s in green}),
                               sampled_groups=len({by_id[s]["group"] for s in sample})))
    return dict(version=VERSION, inventory_sha256=inventory, seed=seed,
                population=len(items), active_green_strata=len(buckets),
                target_defect_percent=5, familywise_confidence_percent=95,
                strata=strata, training_approved=0, training_started=False)


def plan_summary(plan):
    counts = Counter()
    for row in plan["strata"]:
        counts["red"] += len(row["red"])
        counts["yellow"] += len(row["yellow"])
        counts["green_population"] += row["green_population"]
        counts["green_sample"] += len(row["sample"])
    return dict(version=VERSION, population=plan["population"],
                active_green_strata=plan["active_green_strata"],
                red=counts["red"], yellow=counts["yellow"],
                green_population=counts["green_population"],
                green_sample=counts["green_sample"],
                planned_reviews=counts["red"] + counts["yellow"] + counts["green_sample"],
                training_approved=0, training_started=False)


def verify_plan(items, plan):
    if make_plan(items, plan["seed"]) != plan:
        raise ValueError("Stale or changed sampling plan")


def ordered_review(items, plan):
    """Entire original queue, prioritizing red, yellow, then sampled green."""
    items = list(items)
    verify_plan(items, plan)
    keys = [sha for field in ("red", "yellow", "sample")
            for stratum in plan["strata"] for sha in stratum[field]]
    selected = set(keys)
    by_id = {row["sha256"]: row for row in items}
    keys.extend(sorted(set(by_id) - selected))
    return prepare([by_id[k] for k in keys])


def assess(items, plan, reviewed):
    """Assess reviewed sample; never transfer approval to unsampled passages."""
    items = list(items)
    verify_plan(items, plan)
    receipt = reconcile(items, reviewed)
    decisions = {r["sha256"]: r["decision"] for r in receipt["decisions"]}
    strata = []
    for row in plan["strata"]:
        sample = Counter(decisions[s] for s in row["sample"])
        priority = Counter(decisions[s] for s in row["red"] + row["yellow"])
        red_accepted = sum(decisions[s] == "accept" for s in row["red"])
        n = len(row["sample"])
        status = ("not_applicable" if not n else "rejection_detected" if sample["reject"]
                  else "incomplete" if sample["pending"] else "no_rejection_observed")
        strata.append(dict(source=row["source"], split=row["split"],
                           sample_size=n, sample_status=status,
                           sample_decisions={k: sample[k] for k in ("accept", "reject", "pending")},
                           priority_decisions={k: priority[k] for k in ("accept", "reject", "pending")},
                           red_accepted_requires_followup=red_accepted))
    return dict(version=VERSION, plan_sha256=fingerprint(plan), strata=strata,
                all_green_samples_complete_without_rejection=bool(plan["active_green_strata"])
                and all(r["sample_status"] in ("not_applicable", "no_rejection_observed") for r in strata),
                all_flagged_reviewed=all(not r["priority_decisions"]["pending"] for r in strata),
                red_accepted_requires_followup=sum(r["red_accepted_requires_followup"] for r in strata),
                bulk_approved=0, training_started=False, corpus_created=False,
                rights_verified=False, privacy_verified=False)


def main():
    from pilot_triage import collect
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("plan")
    p.add_argument("folder", type=Path)
    p.add_argument("--private-plan", type=Path, required=True)
    p.add_argument("--private-review", type=Path)
    p = subs.add_parser("assess")
    p.add_argument("folder", type=Path)
    p.add_argument("plan", type=Path)
    p.add_argument("review", type=Path)
    p.add_argument("--private-receipt", type=Path, required=True)
    args = parser.parse_args()
    selected, flagged, _ = collect(args.folder)
    items = flagged + selected
    if args.command == "plan":
        plan = make_plan(items, secrets.token_hex(32))
        write_private(args.private_plan, json.dumps(plan, indent=2) + "\n")
        if args.private_review:
            write_private(args.private_review, json.dumps(
                ordered_review(items, plan), ensure_ascii=False, indent=2) + "\n")
        result = plan_summary(plan)
    else:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        reviewed = json.loads(args.review.read_text(encoding="utf-8"))
        result = assess(items, plan, reviewed)
        write_private(args.private_receipt, json.dumps(result, indent=2) + "\n")
        result = {k: v for k, v in result.items() if k not in ("strata", "plan_sha256")}
    print("AHA_BATCH " + json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Batch review failed: " + type(exc).__name__)
