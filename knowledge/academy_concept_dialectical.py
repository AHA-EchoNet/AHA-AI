"""Local dialectical review of concept hypotheses, not a canonical insight writer."""
from collections import Counter
from copy import deepcopy
from academy_concept_network import build, prepare as concept_prepare, summary as concept_summary
from pilot_quality_audit import digest
from pilot_rights_registry import fingerprint

FORMAT="aha-concept-dialectical-review-v1"
DIMENSIONS=("source_fidelity","alternative_explanations","scope_conditions",
            "preserves_valid_prior","productive_question","uncertainty")
OUTCOMES=("pending","retain","revise","unresolved","withdraw")
# Authored prompts, not asserted counterfacts.
CHALLENGES={
    "broader":"Er kategorien gyldig i denne betydningen, eller bare i en bestemt grammatisk sammenheng?",
    "related":"Kan sammenhengen skyldes en tredje faktor, eller være begrenset til én tid eller kultur?",
    "contrast":"Er betydningene faktisk motsetninger, eller bare forskjellige betydninger av samme ord?",
}

def prepare(sheet):
    study=concept_prepare(sheet)
    concept_summary(study)
    graph=build()
    records=[]
    for row in study["rows"]:
        # Preserve complete passages and all candidate senses; no automatic selection.
        records.append(dict(id=fingerprint(row["source"]),source=deepcopy(row["source"]),
                            text=row["original_text"],annotations=deepcopy(row["annotations"])))
    cases=[]
    for edge in graph["edges"]:
        endpoints={edge["source"],edge["target"]}
        anchors=[]
        for r in records:
            for a in r["annotations"]:
                overlap=sorted(endpoints.intersection(a["candidate_senses"]))
                if overlap:
                    anchors.append(dict(record_id=r["id"],start=a["start"],end=a["end"],
                        candidate_senses=overlap,role="context_candidate_not_claim_evidence"))
        case=dict(edge=deepcopy(edge),challenge=CHALLENGES[edge["relation"]],
                  anchors=anchors,status="pending_review")
        case["id"]=fingerprint(case)
        cases.append(case)
    return dict(format=FORMAT,graph_sha256=fingerprint(graph),
                source_worksheet_sha256=fingerprint(sheet),records=records,cases=cases,
                canonical_write=False,training_approved=0,truth_verified=False)

def template(packet):
    return dict(format="aha-concept-dialectical-decisions-v1",
                packet_sha256=fingerprint(packet),
                decisions=[dict(case_id=c["id"],outcome="pending",reviewer="",
                    rationale="",preserved="",changed="",synthesis="",alternative="",
                    scope="",uncertainty="",open_question="",evidence=[],
                    ratings=dict.fromkeys(DIMENSIONS)) for c in packet["cases"]])

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def review(sheet, decisions):
    # Rebuild from the exact input worksheet, never trust a submitted packet.
    packet=prepare(sheet)
    expected=template(packet)
    if (not isinstance(decisions,dict) or set(decisions)!=set(expected)
            or decisions["format"]!=expected["format"]
            or decisions["packet_sha256"]!=expected["packet_sha256"]
            or not isinstance(decisions["decisions"],list)
            or len(decisions["decisions"])!=len(packet["cases"])):
        raise ValueError("Review binding mismatch")
    cases={c["id"]:c for c in packet["cases"]}
    records={r["id"]:r for r in packet["records"]}
    snapshots={r["case_id"]:r for r in expected["decisions"]}
    counts=Counter()
    revisions=[]
    for row in decisions["decisions"]:
        if not isinstance(row,dict) or row.get("case_id") not in cases:
            raise ValueError("Unknown or repeated case")
        case=cases.pop(row["case_id"])
        original=snapshots[row["case_id"]]
        if set(row)!=set(original) or row["outcome"] not in OUTCOMES:
            raise ValueError("Invalid decision")
        outcome=row["outcome"]
        counts[outcome]+=1
        if outcome=="pending":
            if row!=original:
                raise ValueError("Pending decision changed")
            continue
        for key in ("reviewer","rationale","alternative","scope","uncertainty","open_question"):
            if not nonempty(row[key]):
                raise ValueError("Reasoned review required")
        if (not isinstance(row["ratings"],dict) or set(row["ratings"])!=set(DIMENSIONS)
                or any(type(v) is not int or not 0<=v<=2 for v in row["ratings"].values())):
            raise ValueError("Invalid ratings")
        if outcome=="revise":
            if not all(nonempty(row[k]) for k in ("preserved","changed","synthesis")):
                raise ValueError("Revision needs preservation, change and synthesis")
            if row["preserved"].strip().casefold()==row["changed"].strip().casefold():
                raise ValueError("Preservation and change must differ")
        if not isinstance(row["evidence"],list):
            raise ValueError("Invalid references")
        roles=set()
        seen=set()
        allowed={a["record_id"] for a in case["anchors"]}
        for e in row["evidence"]:
            if (not isinstance(e,dict) or set(e)!={"record_id","start","end","quote","sha256","role"}
                    or e["record_id"] not in allowed or e["role"] not in ("support","challenge","scope")):
                raise ValueError("Unbound evidence")
            r=records[e["record_id"]]
            start,end=e["start"],e["end"]
            if (type(start) is not int or type(end) is not int or not 0<=start<end<=len(r["text"])
                    or digest(r["text"])!=r["source"]["passage_sha256"]
                    or e["sha256"]!=r["source"]["passage_sha256"]
                    or e["quote"]!=r["text"][start:end] or not e["quote"].strip()):
                raise ValueError("Evidence span mismatch")
            key=(r["id"],start,end)
            if key in seen:
                raise ValueError("Repeated evidence span")
            seen.add(key)
            roles.add(e["role"])
        # This gate checks local review structure, not correctness of evidence.
        required={"support","challenge"} if outcome in ("retain","revise") else {"challenge"} if outcome=="withdraw" else set()
        if not required<=roles:
            raise ValueError("Missing competing evidence")
        if outcome=="revise":
            revisions.append(dict(case_id=case["id"],prior_edge=deepcopy(case["edge"]),
                preserved=row["preserved"],changed=row["changed"],synthesis=row["synthesis"],
                alternative=row["alternative"],scope=row["scope"],uncertainty=row["uncertainty"],
                open_question=row["open_question"],review_sha256=fingerprint(row),
                source_packet_sha256=fingerprint(packet),status="local_revision_proposal",
                truth_verified=False,canonical_write=False,training_approved=False))
    return dict(format="aha-concept-revision-preview-v1",packet_sha256=fingerprint(packet),
                decisions_sha256=fingerprint(decisions),outcomes=dict(sorted(counts.items())),
                revisions=revisions,truth_verified=False,canonical_write=False,training_approved=0)

def summary(packet):
    return dict(cases=len(packet["cases"]),records=len(packet["records"]),
                cases_with_context=sum(bool(c["anchors"]) for c in packet["cases"]),
                context_anchors=sum(len(c["anchors"]) for c in packet["cases"]),
                review_dimensions=len(DIMENSIONS),review_outcomes=len(OUTCOMES),
                reviewed_cases=0,verified_claims=0,canonical_write=False,training_approved=0)
