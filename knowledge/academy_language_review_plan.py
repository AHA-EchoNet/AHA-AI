"""Plan separate language review routes; never changes original records or approvals."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from academy_orthography_review import orthography
from pilot_quality_audit import audit, SOURCES
from pilot_rights_registry import load_pilot, archive_revisions
from pilot_decisions import prepare, reconcile
from pilot_priority import preserve_review
from pilot_training_plan import LIMITS
from speech_priority import load_metadata, prioritize
from literature_intake import write_private

MODERN={"bokmal_metadata_and_signals_review","bokmal_signals_metadata_unconfirmed"}
OTHER={"historical_spelling_review","nynorsk_review","dialect_review","mixed_signals_review"}


def plan(items):
    items=list(items)
    reconcile(items,prepare(items))
    risks=audit(items)
    entries=[]
    for item,risk in zip(items,risks):
        profile=orthography(item["text"],item["language_hint"])
        route=profile["route"]
        if risk["level"]=="red":
            lane="blocked_risk"
        elif route in OTHER:
            lane="separate_language_review"
        elif item["language_hint"] in ("nn","nno","da","dan"):
            lane="separate_language_review"
        elif route in MODERN:
            lane="modern_bokmal_review"
        elif item["language_hint"] in ("nb","nb-NO","nob"):
            lane="metadata_only_review"
        else:
            lane="unresolved_language_review"
        entries.append((item,lane,risk["level"],profile))
    ranks={"modern_bokmal_review":0,"metadata_only_review":1,
           "unresolved_language_review":2,"separate_language_review":3,"blocked_risk":4}
    ordered=sorted(entries,key=lambda e:(ranks[e[1]],e[2]!="green",e[0]["sha256"]))
    result={}
    for split,(min_records,min_groups,max_bytes) in LIMITS.items():
        subset=[e for e in entries if e[0]["split"]==split]
        lanes=Counter(e[1] for e in subset)
        potential=[e[0] for e in subset if e[1] in ("modern_bokmal_review","metadata_only_review")]
        groups=len({r["group"] for r in potential})
        result[split]=dict(records=len(subset),lanes=dict(sorted(lanes.items())),
            sources={s:dict(sorted(Counter(e[1] for e in subset if e[0]["source"]==s).items())) for s in SOURCES},
            modern_review_candidates=len(potential),candidate_groups=groups,
            candidate_record_shortfall=max(0,min_records-len(potential)),
            candidate_group_shortfall=max(0,min_groups-groups),
            recorded_approved=0)
    return [e[0] for e in ordered],dict(format="aha-language-review-plan-v1",
        inventory=len(items),splits=result,advisory_only=True,language_verified=False,
        training_approved=0,training_started=False,original_text_modified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--public-aggregate-probe",action="store_true")
    mode.add_argument("--private-review",type=Path)
    p.add_argument("--previous-review",type=Path)
    a=p.parse_args()
    if a.previous_review and not a.private_review:
        p.error("Previous review requires private output")
    try:
        items,revisions=load_pilot(a.folder)
        prioritize(items,load_metadata(a.folder/"speech"))
        ordered,report=plan(items)
        if archive_revisions(a.folder)!=revisions:
            raise ValueError("Archives changed during review planning")
        if a.private_review:
            queue=prepare(ordered)
            if a.previous_review:
                queue=preserve_review(ordered,json.loads(a.previous_review.read_text(encoding="utf-8")))
            write_private(a.private_review,json.dumps(queue,ensure_ascii=False,indent=2)+"\n")
        print("AHA_LANGUAGE_REVIEW_PLAN "+json.dumps(report,sort_keys=True))
    except Exception as exc:
        print("Language review plan blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
