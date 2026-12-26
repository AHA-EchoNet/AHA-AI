"""Versioned local insight proposals; never a canonical memory or trainer."""
from collections import Counter
from copy import deepcopy
from academy_concept_dialectical import review
from academy_concept_network import build
from pilot_rights_registry import fingerprint

FORMAT="aha-local-insight-history-v1"
MAX_PRIORS=8
MAX_ENTRIES=512

def empty():
    return dict(format=FORMAT, entries=[], head=None, canonical_write=False,
                truth_verified=False, training_approved=0)

def edge_key(edge):
    return fingerprint(edge)

def validate(ledger):
    if not isinstance(ledger,dict) or set(ledger)!=set(empty()):
        raise ValueError("Invalid ledger schema")
    if any(ledger[k]!=empty()[k] for k in ("format","canonical_write","truth_verified","training_approved")):
        raise ValueError("Not a local proposal history")
    entries=ledger["entries"]
    if not isinstance(entries,list) or len(entries)>MAX_ENTRIES:
        raise ValueError("Invalid history length")
    edges={edge_key(e):e for e in build()["edges"]}
    seen=set()
    revisions=set()
    latest={}
    prev=None
    for i,entry in enumerate(entries,1):
        if set(entry)!={"id","sequence","previous","supersedes","edge_key","revision","evidence","decision","status"}:
            raise ValueError("Invalid entry fields")
        body={k:v for k,v in entry.items() if k!="id"}
        if (entry["id"]!=fingerprint(body) or entry["id"] in seen
                or type(entry["sequence"]) is not int or entry["sequence"]!=i
                or entry["previous"]!=prev or entry["status"]!="local_proposal"):
            raise ValueError("Broken history chain")
        r=entry["revision"]
        key=entry["edge_key"]
        if (key not in edges or r["prior_edge"]!=edges[key]
                or entry["supersedes"]!=latest.get(key)
                or r["status"]!="local_revision_proposal"
                or r["truth_verified"] is not False or r["canonical_write"] is not False
                or r["training_approved"] is not False):
            raise ValueError("Invalid proposal ancestry")
        decision=entry["decision"]
        if (decision["outcome"]!="revise" or decision["case_id"]!=r["case_id"]
                or fingerprint(decision)!=r["review_sha256"]
                or entry["evidence"]!=decision["evidence"]
                or not {"support","challenge"}<={e["role"] for e in entry["evidence"]}):
            raise ValueError("Missing review provenance")
        for field in ("preserved","changed","synthesis","alternative","scope","uncertainty","open_question"):
            if r[field]!=decision[field]:
                raise ValueError("Proposal differs from its review")
        revision_id=(r["source_packet_sha256"],r["review_sha256"])
        if revision_id in revisions:
            raise ValueError("Duplicate revision")
        revisions.add(revision_id)
        seen.add(entry["id"])
        latest[key]=entry["id"]
        prev=entry["id"]
    if ledger["head"]!=prev:
        raise ValueError("Head mismatch")
    return True

def append_review(ledger,sheet,decisions,*,expected_head):
    """Pure append. Caller must persist atomically and coordinate concurrent writes."""
    validate(ledger)
    if expected_head!=ledger["head"]:
        raise ValueError("Stale history head")
    preview=review(sheet,decisions)
    result=deepcopy(ledger)
    existing={(e["revision"]["source_packet_sha256"],e["revision"]["review_sha256"])
              for e in result["entries"]}
    by_case={r["case_id"]:r for r in decisions["decisions"]}
    latest={e["edge_key"]:e["id"] for e in result["entries"]}
    for revision in preview["revisions"]:
        identity=(revision["source_packet_sha256"],revision["review_sha256"])
        if identity in existing:
            continue
        if len(result["entries"])>=MAX_ENTRIES:
            raise ValueError("Local history capacity reached")
        key=edge_key(revision["prior_edge"])
        decision=by_case[revision["case_id"]]
        entry=dict(sequence=len(result["entries"])+1,previous=result["head"],
                   supersedes=latest.get(key),edge_key=key,revision=deepcopy(revision),
                   evidence=deepcopy(decision["evidence"]),decision=deepcopy(decision),
                   status="local_proposal")
        entry["id"]=fingerprint(entry)
        result["entries"].append(entry)
        result["head"]=entry["id"]
        latest[key]=entry["id"]
        existing.add(identity)
    validate(result)
    return result

def compare(ledger,concept_ids,*,limit=MAX_PRIORS,include_superseded=False):
    """Rank by shared concept endpoints and recency; no semantic entailment."""
    validate(ledger)
    valid={n["id"] for n in build()["nodes"]}
    if (not isinstance(concept_ids,(tuple,list)) or not concept_ids
            or any(not isinstance(x,str) or x not in valid for x in concept_ids)
            or type(limit) is not int or not 1<=limit<=MAX_PRIORS
            or type(include_superseded) is not bool):
        raise ValueError("Invalid comparison request")
    requested=set(concept_ids)
    latest={e["edge_key"]:e["id"] for e in ledger["entries"]}
    matches=[]
    for e in ledger["entries"]:
        current=latest[e["edge_key"]]==e["id"]
        if not current and not include_superseded:
            continue
        edge=e["revision"]["prior_edge"]
        shared=sorted(requested.intersection((edge["source"],edge["target"])))
        if shared:
            matches.append(dict(entry_id=e["id"],sequence=e["sequence"],
                shared_concepts=shared,current_proposal=current,revision=deepcopy(e["revision"]),
                status="comparison_candidate",truth_verified=False))
    matches.sort(key=lambda r:(-len(r["shared_concepts"]),-r["sequence"],r["entry_id"]))
    return dict(format="aha-local-insight-comparison-v1",matches=matches[:limit],
                total_matches=len(matches),limit=limit,automatic_synthesis=False,
                canonical_write=False,truth_verified=False)

def summary(ledger):
    validate(ledger)
    entries=ledger["entries"]
    return dict(proposals=len(entries),current_proposals=len({e["edge_key"] for e in entries}),
                superseded_proposals=sum(e["supersedes"] is not None for e in entries),
                comparison_limit=MAX_PRIORS,capacity=MAX_ENTRIES,
                truth_verified=False,canonical_write=False,training_approved=0)
