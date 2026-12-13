"""Explicit local event intake and review planning; no background worker or truth claims."""
from collections import Counter
from copy import deepcopy
from academy_concept_network import build
from academy_concept_dialectical import CHALLENGES
from academy_insight_history import compare, validate as validate_history
from pilot_language_profile import WORD
from pilot_quality_audit import digest
from pilot_rights_registry import fingerprint

FORMAT="aha-local-event-queue-v1"
KINDS=("text","observation","source","reflection")
MAX_EVENTS=256
MAX_CASES=8
MAX_TEXT=16000
# Small authored routing vocabulary; these are lexical hints, never selected senses.
EXTRA={
    "utdanning":("education",),"kunnskap":("knowledge",),"kultur":("culture",),
    "norm":("social-norm",),"normer":("social-norm",),"verdighet":("dignity",),
    "ansvar":("responsibility",),"forpliktelse":("obligation",),
    "kunne":("ability","possibility"),"evne":("ability",),"mulighet":("possibility",),
    "kjøper":("customer",),"rolig":("calm",),"urolig":("unease",),
    "disiplin":("discipline",),"behov":("need",),"interesse":("interest",),
    "tilhørighet":("belonging",),"bolig":("dwelling",),"tilstand":("condition",),
}

def event(key,kind,text,source_reference=""):
    if (not isinstance(key,str) or not key.strip() or len(key)>128
            or kind not in KINDS or not isinstance(text,str) or not text.strip()
            or len(text)>MAX_TEXT or not isinstance(source_reference,str)
            or len(source_reference)>2048):
        raise ValueError("Invalid event")
    if kind=="source" and not source_reference.strip():
        raise ValueError("Source reference required")
    body=dict(key=key,kind=kind,text=text,text_sha256=digest(text),
              source_reference=source_reference,source_verified=False)
    return dict(body,id=fingerprint(body))

def check_event(e):
    if not isinstance(e,dict) or set(e)!={"key","kind","text","text_sha256","source_reference","source_verified","id"}:
        raise ValueError("Invalid event schema")
    if e!=event(e["key"],e["kind"],e["text"],e["source_reference"]):
        raise ValueError("Event content changed")

def identify(text):
    graph=build()
    forms={}
    for n in graph["nodes"]:
        for form in n["forms"]:
            forms.setdefault(form,set()).add(n["id"])
    for form,ids in EXTRA.items():
        forms.setdefault(form,set()).update(ids)
    matches=[]
    for m in WORD.finditer(text):
        senses=sorted(forms.get(m.group().casefold(),()))
        if senses:
            matches.append(dict(start=m.start(),end=m.end(),original=m.group(),
                                candidate_senses=senses,selected_sense=None))
    return matches

def plan(e,history):
    check_event(e)
    validate_history(history)
    hits=identify(e["text"])
    ids=sorted({x for h in hits for x in h["candidate_senses"]})
    prior=compare(history,ids) if ids else dict(matches=[],total_matches=0)
    questions=[]
    for edge in build()["edges"]:
        shared=sorted(set(ids).intersection((edge["source"],edge["target"])))
        if not shared:
            continue
        questions.append(dict(edge=deepcopy(edge),shared_concepts=shared,
            question=edge["question"],challenge=CHALLENGES[edge["relation"]],
            relation_verified=False))
    questions.sort(key=lambda q:(-len(q["shared_concepts"]),fingerprint(q["edge"])))
    return dict(format="aha-event-review-plan-v1",event_id=e["id"],
                history_head=history["head"],mentions=hits,concept_candidates=ids,
                prior_candidates=prior["matches"],prior_total=prior["total_matches"],
                questions=questions[:MAX_CASES],question_total=len(questions),
                status="needs_review" if ids else "unmapped",
                source_verified=False,automatic_synthesis=False,
                canonical_write=False,training_approved=0)

def empty():
    return dict(format=FORMAT,entries=[],head=None,canonical_write=False)

def validate(queue):
    if not isinstance(queue,dict) or set(queue)!=set(empty()) or queue["format"]!=FORMAT or queue["canonical_write"] is not False:
        raise ValueError("Invalid queue")
    if not isinstance(queue["entries"],list) or len(queue["entries"])>MAX_EVENTS:
        raise ValueError("Invalid queue capacity")
    prev=None
    keys=set()
    for i,r in enumerate(queue["entries"],1):
        if set(r)!={"sequence","previous","event","plan","id"}:
            raise ValueError("Invalid entry")
        check_event(r["event"])
        if (type(r["sequence"]) is not int or r["sequence"]!=i or r["previous"]!=prev
                or r["event"]["key"] in keys
                or fingerprint({k:v for k,v in r.items() if k!="id"})!=r["id"]):
            raise ValueError("Broken queue chain")
        p=r["plan"]
        if (p["event_id"]!=r["event"]["id"] or p["mentions"]!=identify(r["event"]["text"])
                or p["source_verified"] is not False or p["canonical_write"] is not False
                or p["automatic_synthesis"] is not False or p["training_approved"]!=0
                or len(p["prior_candidates"])>8 or len(p["questions"])>MAX_CASES):
            raise ValueError("Invalid review plan")
        keys.add(r["event"]["key"])
        prev=r["id"]
    if queue["head"]!=prev:
        raise ValueError("Queue head mismatch")
    return True

def ingest(queue,e,history,*,expected_head):
    validate(queue)
    check_event(e)
    validate_history(history)
    if queue["head"]!=expected_head:
        raise ValueError("Stale queue head")
    for r in queue["entries"]:
        if r["event"]["key"]==e["key"]:
            if r["event"]!=e:
                raise ValueError("Conflicting event key")
            return deepcopy(queue)
    if len(queue["entries"])>=MAX_EVENTS:
        raise ValueError("Event capacity reached")
    result=deepcopy(queue)
    r=dict(sequence=len(result["entries"])+1,previous=result["head"],
           event=deepcopy(e),plan=plan(e,history))
    r["id"]=fingerprint(r)
    result["entries"].append(r)
    result["head"]=r["id"]
    validate(result)
    return result

def summary(queue):
    validate(queue)
    entries=queue["entries"]
    return dict(events=len(entries),kinds=dict(sorted(Counter(r["event"]["kind"] for r in entries).items())),
                review_status=dict(sorted(Counter(r["plan"]["status"] for r in entries).items())),
                mentions=sum(len(r["plan"]["mentions"]) for r in entries),
                prior_candidates=sum(len(r["plan"]["prior_candidates"]) for r in entries),
                questions=sum(len(r["plan"]["questions"]) for r in entries),
                automatic_synthesis=False,canonical_write=False,training_approved=0)
