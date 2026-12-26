"""Local handoff from a rebuilt Fagverket worksheet to canonical review.

The operator attests permission for local review only. No inferred approval,
no training rights, no automatic publication or production ingestion.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

from fagverk_dialectical_review import load_plan, verify_decisions, fingerprint, DIMENSIONS
from pilot_rights_registry import is_sha, parse_date
from literature_intake import write_private


def make_handoff(packet, review, permission, *, today=None):
    today = today or date.today()
    verify_decisions(packet, review)
    if set(permission) != {"worksheet_sha256","case_id","review_sha256","use","reviewer",
                           "basis","evidence_url","evidence_sha256","reviewed_on","valid_until",
                           "local_review_allowed"}:
        raise ValueError("Explicit local review permission required")
    if (permission["worksheet_sha256"] != fingerprint(packet)
            or permission["review_sha256"] != fingerprint(review)
            or permission["use"] != "local_dialectical_review"
            or permission["local_review_allowed"] is not True):
        raise ValueError("Permission does not match review")
    for field in ("reviewer","basis"):
        if not isinstance(permission[field],str) or not permission[field].strip():
            raise ValueError("Documented permission required")
    url=urlsplit(permission["evidence_url"])
    if url.scheme!="https" or not url.hostname or url.username or url.password or not is_sha(permission["evidence_sha256"]):
        raise ValueError("Documented HTTPS evidence required")
    checked=parse_date(permission["reviewed_on"])
    if checked>today or (permission["valid_until"] and
                         parse_date(permission["valid_until"])<today):
        raise ValueError("Permission is not current")
    case=next((c for c in packet["cases"] if c["id"]==permission["case_id"]),None)
    row=next((r for r in review["decisions"] if r["case_id"]==permission["case_id"]),None)
    if case is None or row is None or row["outcome"] not in ("retain","revise"):
        raise ValueError("Reviewed case required")
    if row["ratings"]["source_fidelity"]!=2 or any(row["ratings"][d]<1 for d in DIMENSIONS):
        raise ValueError("Case quality below review threshold")
    def selected(records):
        by_key={r["key"]:r for r in records}
        keys=list(dict.fromkeys(r["key"] for r in row["evidence"] if r["key"] in by_key))
        if not keys:
            raise ValueError("Missing source anchors")
        return [by_key[k] for k in keys]
    # Only send selected, complete source paragraphs, not arbitrary generated hypotheses.
    prior=selected(case["analytical_passages"])
    incoming=selected(case["factual_evidence_candidates"])
    if len(prior)!=1 or len(incoming)!=1:
        raise ValueError("Select exactly one paragraph of each type for this bounded pilot")
    return dict(format="aha-academy-dialectical-handoff-v1",case_id=case["id"],
                worksheet_sha256=fingerprint(packet),review_sha256=fingerprint(review),
                permission_sha256=fingerprint(permission),valid_until=permission["valid_until"],
                source=case["source"],source_sha256=case["source_sha256"],
                prior=prior[0],incoming=incoming[0],
                local_review_only=True,recorded_permission=True,training_approved=False,
                truth_verified=False,canonical_write=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("plan","checkout","review","permission","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--confirm-local-review",action="store_true",required=True)
    a=p.parse_args()
    try:
        packet=load_plan(json.loads(a.plan.read_text(encoding="utf-8")),a.checkout)
        handoff=make_handoff(packet,json.loads(a.review.read_text(encoding="utf-8")),
                              json.loads(a.permission.read_text(encoding="utf-8")))
        raw=json.dumps(handoff,ensure_ascii=False,indent=2)+"\n"
        write_private(a.out,raw)
        from fagverk_dialectical_review import digest
        print("AHA_ACADEMY_HANDOFF "+json.dumps(dict(sha256=digest(raw.encode()),
              cases=1,training_approved=0,canonical_write=False)))
    except Exception as exc:
        print("Academy handoff blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
