"""Bounded synthesis proposals: deterministic baseline and optional model adapter."""
from copy import deepcopy
from collections import Counter
from academy_integrated_learning import session
from academy_concept_dialectical import DIMENSIONS
from pilot_quality_audit import digest
from pilot_rights_registry import fingerprint

FORMAT="aha-synthesis-proposal-v1"
MAX_FIELD=2400
FIELDS=("preserved","changed","synthesis","alternative","scope","uncertainty","open_question")

def context(state,event_id,sheet):
    s=session(state,event_id,sheet)
    event=next(r["event"] for r in state["queue"]["entries"] if r["event"]["id"]==event_id)
    priors=[dict(id=p["entry_id"],text=p["revision"]["synthesis"],
                 scope=p["revision"]["scope"],uncertainty=p["revision"]["uncertainty"],
                 shared_concepts=p["shared_concepts"])
            for p in s["event_plan"]["prior_candidates"]]
    return dict(format="aha-synthesis-context-v1",session_sha256=fingerprint(s),
                event_id=event_id,incoming=dict(text=event["text"],sha256=event["text_sha256"],
                source_verified=False),priors=priors,
                questions=deepcopy(s["event_plan"]["questions"]),
                mentions=deepcopy(s["event_plan"]["mentions"]),
                eligible_cases=deepcopy(s["eligible_cases"]),status=s["status"])

def baseline(c):
    """Combine anchored prior statements and new questions, not inferred facts."""
    if not c["questions"]:
        return None
    q=c["questions"][0]
    previous=c["priors"]
    if previous:
        preserved="Tidligere forslag til vurdering: "+" | ".join(
            p["text"][:180] for p in previous)
    else:
        preserved="Ingen tidligere innsiktsforslag er tilgjengelige for dette emnet."
    return dict(preserved=preserved,
        changed="Den nye teksten gjør det relevant å undersøke om tidligere forståelse har tilstrekkelig rekkevidde.",
        synthesis="Arbeidshypotese: Undersøk den nye teksten sammen med tidligere forslag før begrepsforbindelsen eventuelt revideres. "+q["question"],
        alternative=q["challenge"],
        scope="Avgrenset til de registrerte tekstene og begrepskandidatene.",
        uncertainty="Ordtreff og tidligere forslag er ikke bevis. Betydning og kildegrunnlag må vurderes.",
        open_question=q["question"],
        prior_ids=[p["id"] for p in previous],
        incoming_spans=[dict(start=m["start"],end=m["end"],quote=m["original"])
                        for m in c["mentions"][:8]])

def assess(c,draft):
    """Structural checks only: no semantic truth, novelty, or argument scoring."""
    if not isinstance(draft,dict) or set(draft)!=set(FIELDS)|{"prior_ids","incoming_spans"}:
        raise ValueError("Unexpected draft schema")
    for k in FIELDS:
        if not isinstance(draft[k],str) or not draft[k].strip() or len(draft[k])>MAX_FIELD:
            raise ValueError("Missing or oversized synthesis field")
    if draft["preserved"].strip().casefold()==draft["changed"].strip().casefold():
        raise ValueError("Distinguish preservation and change")
    ids=[p["id"] for p in c["priors"]]
    if not isinstance(draft["prior_ids"],list) or draft["prior_ids"]!=ids:
        raise ValueError("Prior comparison coverage mismatch")
    if not isinstance(draft["incoming_spans"],list) or not 1<=len(draft["incoming_spans"])<=8:
        raise ValueError("Incoming text anchors required")
    text=c["incoming"]["text"]
    if digest(text)!=c["incoming"]["sha256"]:
        raise ValueError("Incoming text changed")
    seen=set()
    for s in draft["incoming_spans"]:
        if not isinstance(s,dict) or set(s)!={"start","end","quote"}:
            raise ValueError("Invalid anchor")
        a,b=s["start"],s["end"]
        if (type(a) is not int or type(b) is not int or not 0<=a<b<=len(text)
                or s["quote"]!=text[a:b] or not s["quote"].strip() or (a,b) in seen):
            raise ValueError("Incoming anchor mismatch")
        seen.add((a,b))
    return dict(structural_checks_passed=True,prior_coverage=len(ids),
                incoming_anchors=len(seen),quality_dimensions={k:"human_review_required" for k in DIMENSIONS},
                factual_accuracy_verified=False,semantic_novelty_verified=False,
                contradiction_verified=False)

def propose(state,event_id,sheet,*,generator=None,allow_model=False):
    c=context(state,event_id,sheet)
    if generator is not None and (allow_model is not True or not callable(generator)):
        raise ValueError("Explicit local generator opt-in required")
    if not c["questions"] or not c["mentions"]:
        return dict(format=FORMAT,status="abstained",context_sha256=fingerprint(c),
                    draft=None,model_called=False,truth_verified=False,
                    canonical_write=False,training_approved=0)
    # Callable receives data, not tools or write access. Caller is responsible
    # for its privacy, execution limits and model identity.
    draft=baseline(c) if generator is None else generator(deepcopy(c))
    quality=assess(c,draft)
    result=dict(format=FORMAT,status="unreviewed_proposal",context_sha256=fingerprint(c),
                session_sha256=c["session_sha256"],origin="rule_based" if generator is None else "caller_generator",
                draft=deepcopy(draft),quality=quality,model_called=None if generator is not None else False,
                eligible_for_local_review=c["status"]=="review_ready",
                truth_verified=False,canonical_write=False,training_approved=0)
    result["proposal_sha256"]=fingerprint(result)
    return result

def summary(proposal):
    return dict(status=proposal["status"],origin=proposal.get("origin"),
                prior_coverage=proposal.get("quality",{}).get("prior_coverage",0),
                incoming_anchors=proposal.get("quality",{}).get("incoming_anchors",0),
                truth_verified=False,canonical_write=False,training_approved=0)
