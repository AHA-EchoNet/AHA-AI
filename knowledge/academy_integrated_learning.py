"""Integrated local Academy review session; no automatic facts or model training."""
from copy import deepcopy
from collections import Counter
import academy_event_learning as events
import academy_insight_history as history
import academy_concept_dialectical as dialectic
from academy_semantic_contrast import grade
from academy_historical_language import prepare as historical_prepare
from academy_context_language import prepare as contextual_prepare
from pilot_rights_registry import fingerprint

FORMAT="aha-integrated-learning-v1"

def empty():
    return dict(format=FORMAT,queue=events.empty(),history=history.empty(),
                receipts=[],canonical_write=False,training_approved=0)

def validate(state):
    if not isinstance(state,dict) or set(state)!=set(empty()) or state["format"]!=FORMAT or state["canonical_write"] is not False or type(state["training_approved"]) is not int or state["training_approved"]!=0:
        raise ValueError("Invalid local learning state")
    events.validate(state["queue"])
    history.validate(state["history"])
    event_ids={r["event"]["id"] for r in state["queue"]["entries"]}
    entries={r["id"]:r for r in state["history"]["entries"]}
    seen=set()
    if not isinstance(state["receipts"],list):
        raise ValueError("Invalid receipts")
    for r in state["receipts"]:
        if (set(r)!={"event_id","entry_id","prior_ids","review_sha256","session_sha256"}
                or r["event_id"] not in event_ids or r["entry_id"] not in entries
                or r["entry_id"] in seen or len(r["prior_ids"])>8
                or len(set(r["prior_ids"]))!=len(r["prior_ids"])
                or any(p not in entries or entries[p]["sequence"]>=entries[r["entry_id"]]["sequence"] for p in r["prior_ids"])
                or r["review_sha256"]!=entries[r["entry_id"]]["revision"]["review_sha256"]):
            raise ValueError("Invalid review receipt")
        seen.add(r["entry_id"])
    if seen!=set(entries):
        raise ValueError("Missing integrated provenance")
    return True

def receive(state,event,*,expected_sha256):
    validate(state)
    if fingerprint(state)!=expected_sha256:
        raise ValueError("Stale learning state")
    result=deepcopy(state)
    result["queue"]=events.ingest(state["queue"],event,state["history"],expected_head=state["queue"]["head"])
    validate(result)
    return result

def session(state,event_id,sheet):
    validate(state)
    selected=next((r["event"] for r in state["queue"]["entries"] if r["event"]["id"]==event_id),None)
    if selected is None:
        raise ValueError("Unknown event")
    plan=events.plan(selected,state["history"])
    packet=dialectic.prepare(sheet)
    source_records=[r for r in packet["records"] if r["text"]==selected["text"]
                    and r["source"]["passage_sha256"]==selected["text_sha256"]]
    allowed_edges={fingerprint(q["edge"]) for q in plan["questions"]}
    source_ids={r["id"] for r in source_records}
    cases=[c["id"] for c in packet["cases"] if fingerprint(c["edge"]) in allowed_edges
           and any(a["record_id"] in source_ids for a in c["anchors"])]
    # Existing language modules remain separate outputs; nothing is modernized.
    historical=historical_prepare(sheet)
    contextual=contextual_prepare(sheet)
    return dict(format="aha-learning-session-v1",state_sha256=fingerprint(state),
                event_id=event_id,history_head=state["history"]["head"],
                event_plan=plan,worksheet_sha256=fingerprint(sheet),
                source_record_ids=sorted(source_ids),eligible_cases=cases,
                historical=historical,contextual=contextual,
                decisions=dialectic.template(packet),
                synthesis_template=dict(preserved="",changed="",synthesis="",uncertainty="",
                    prior_ids=[r["entry_id"] for r in plan["prior_candidates"]]),
                status="review_ready" if cases else "needs_source_or_mapping",
                truth_verified=False,automatic_synthesis=False)

def commit_review(state,event_id,sheet,decisions,*,expected_session_sha256):
    current=session(state,event_id,sheet)
    if fingerprint(current)!=expected_session_sha256:
        raise ValueError("Stale or altered review session")
    if current["status"]!="review_ready":
        raise ValueError("Source-linked review required")
    preview=dialectic.review(sheet,decisions)
    by_case={r["case_id"]:r for r in decisions["decisions"]}
    active=[r for r in decisions["decisions"] if r["outcome"]!="pending"]
    if not active or any(r["outcome"]!="revise" or r["case_id"] not in current["eligible_cases"] for r in active):
        raise ValueError("Only linked revision decisions can enter this pilot")
    for r in active:
        if r["ratings"]["source_fidelity"]!=2 or any(v<1 for v in r["ratings"].values()):
            raise ValueError("Review quality below threshold")
        if not any(e["record_id"] in current["source_record_ids"] for e in r["evidence"]):
            raise ValueError("Revision must cite incoming passage")
    result=deepcopy(state)
    result["history"]=history.append_review(state["history"],sheet,decisions,expected_head=state["history"]["head"])
    prior_ids=current["synthesis_template"]["prior_ids"]
    for entry in result["history"]["entries"][len(state["history"]["entries"]):]:
        result["receipts"].append(dict(event_id=event_id,entry_id=entry["id"],
            prior_ids=deepcopy(prior_ids),review_sha256=entry["revision"]["review_sha256"],
            session_sha256=expected_session_sha256))
    validate(result)
    return result

def exam(responses):
    result=grade(responses)
    return dict(language=result,model_evaluation=False,actual_training=False,
                dialectical_assessment="separate_review_gate")

def summary(state):
    validate(state)
    return dict(events=events.summary(state["queue"])["events"],
                proposals=history.summary(state["history"])["proposals"],
                linked_reviews=len(state["receipts"]),
                event_types=events.summary(state["queue"])["kinds"],
                training_approved=0,truth_verified=False,canonical_write=False)
