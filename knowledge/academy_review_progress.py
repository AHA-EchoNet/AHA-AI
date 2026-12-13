"""Aggregate progress of actual individual review; never approves or trains."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import sys

from pilot_decisions import reconcile
from pilot_quality_audit import audit, SOURCES, normalized_words
from pilot_rights_registry import validate_registry, load_pilot, archive_revisions
from pilot_holdout import prepare_holdout, collect_candidates
from pilot_holdout_review import verify_review, MIN_RECORDS, MIN_GROUPS
from pilot_training_plan import LIMITS
from speech_priority import load_metadata, prioritize


def progress(items,revisions,registry,review,holdout,holdout_review,*,today=None):
    today=today or date.today()
    items=list(items)
    reconcile(items,review)
    _,rights=validate_registry(items,revisions,registry,today=today)
    risk={r["sha256"]:r for r in audit(items)}
    reviewers=[r["reviewer"] for r in review if r["decision"]=="accept"]
    reviewers += [s["reviewer"] for s in registry["scopes"]
                  if all(v=="granted" for v in s["permissions"].values())]
    exam=verify_review(holdout,holdout_review,today=today,training_reviewers=reviewers)
    duplicate=Counter(" ".join(normalized_words(r["item"]["text"])) for r in review
                      if r["decision"]=="accept" and len(normalized_words(r["item"]["text"]))>=8)
    splits={}
    for split,(minimum,groups_min,max_bytes) in LIMITS.items():
        counts=Counter()
        by_source={source:Counter() for source in SOURCES}
        groups=set()
        size=0
        for row in review:
            item=row["item"]
            if item["split"]!=split:
                continue
            sha=item["sha256"]
            decision=row["decision"]
            status=rights[sha]["status"]
            quality=risk[sha]["level"]
            flags=[]
            if quality=="red":
                flags.append("red_risk")
            if status!="recorded_all_permissions":
                flags.append("rights_not_current")
            if decision=="accept":
                if quality=="yellow" and not row["reason"].strip():
                    flags.append("warning_reason_missing")
                if row["rights_basis"].strip()!=rights[sha]["basis"].strip():
                    flags.append("rights_basis_mismatch")
                if duplicate[" ".join(normalized_words(item["text"]))]>1:
                    flags.append("duplicate_accepted")
            counts[decision]+=1
            source=by_source[item["source"]]
            source[decision]+=1
            for flag in flags:
                counts[decision+"_"+flag]+=1
            if decision=="accept" and not flags:
                counts["recorded_ready"]+=1
                source["recorded_ready"]+=1
                groups.add(item["group"])
                size+=len(item["text"].encode("utf-8"))
            if decision=="pending" and not flags:
                counts["pending_with_current_rights"]+=1
                source["pending_with_current_rights"]+=1
            if decision=="accept" and flags:
                counts["accepted_blocked"]+=1
        splits[split]=dict(decisions={k:counts[k] for k in ("pending","reject","accept")},
                           recorded_ready=counts["recorded_ready"],accepted_blocked=counts["accepted_blocked"],
                           pending_with_current_rights=counts["pending_with_current_rights"],
                           groups=len(groups),utf8_bytes=size,
                           record_shortfall=max(0,minimum-counts["recorded_ready"]),
                           group_shortfall=max(0,groups_min-len(groups)),bytes_above_limit=size>max_bytes,
                           sources={k:{field:v[field] for field in ("pending","reject","accept","recorded_ready","pending_with_current_rights")} for k,v in by_source.items()},
                           blockers={k:v for k,v in sorted(counts.items()) if k.startswith(("accept_","pending_")) and k!="pending_with_current_rights"})
    return dict(format="aha-academy-review-progress-v1",inventory=len(items),splits=splits,
                evaluation=dict(candidates=len(holdout["rows"]),recorded_accepted=len(exam["accepted"]),
                    groups=exam["groups"],sources=len(exam["sources"]),
                    record_shortfall=max(0,MIN_RECORDS-len(exam["accepted"])),
                    group_shortfall=max(0,MIN_GROUPS-exam["groups"]),blockers=exam["blockers"]),
                advisory_only=True,package_verified=False,training_authorized=False,
                training_started=False,rights_independently_verified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("folder","registry","review","holdout","holdout_review"):
        p.add_argument(name,type=Path)
    p.add_argument("--confirm-local-review",action="store_true",required=True)
    a=p.parse_args()
    try:
        items,revisions=load_pilot(a.folder)
        prioritize(items,load_metadata(a.folder/"speech"))
        registry,review,holdout,holdout_review=[json.loads(v.read_text(encoding="utf-8"))
            for v in (a.registry,a.review,a.holdout,a.holdout_review)]
        if prepare_holdout(items,collect_candidates(a.folder),revisions,**holdout["quotas"])!=holdout:
            raise ValueError("Changed holdout plan")
        result=progress(items,revisions,registry,review,holdout,holdout_review)
        if archive_revisions(a.folder)!=revisions:
            raise ValueError("Archives changed during review")
        print("AHA_REVIEW_PROGRESS "+json.dumps(result,sort_keys=True))
    except Exception as exc:
        print("Review progress blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
