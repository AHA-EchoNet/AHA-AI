"""Read-only quality triage for synthetic Academy draft material.

Flags are for human review, not a score of truth or permission to train.
"""
import argparse
import itertools
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from academy_pilot import prepare
from training_academy import write_private,TASKS

def words(text):
    return re.findall(r"\w+",unicodedata.normalize("NFC",text).casefold())

def shingles(text,n=3):
    w=words(text)
    return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}

def similarity(a,b):
    union=a|b
    return len(a&b)/len(union) if union else 0.

def triage(bundle):
    if bundle["mode"]!="demo" or bundle["approved_examples"]!=0 or bundle["independent_review"] is not False:
        raise ValueError("Pending synthetic bundle required")
    rows=bundle["briefs"]
    if not rows or len(rows)>1000 or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Unexpected draft count or identity")
    for r in rows:
        if any(r[k] is not False for k in ("training_approved","redistribution_approved","public_content")) or r["reviewer"] or any(r["checks"].values()):
            raise ValueError("No review or approval permitted")
    flags=[]
    for a,b in itertools.combinations(rows,2):
        # Compare answers independently of their evidence or source text.
        sim=similarity(shingles(a["answer"]),shingles(b["answer"]))
        if sim>=.55:
            flags.append({"type":"near_duplicate_answer","ids":[a["id"],b["id"]],"similarity":round(sim,3)})
        qsim=similarity(shingles(a["question"]),shingles(b["question"]))
        if qsim>=.65:
            flags.append({"type":"near_duplicate_question","ids":[a["id"],b["id"]],"similarity":round(qsim,3)})
    for r in rows:
        if r["skill"] not in TASKS:raise ValueError("Unknown skill")
        answer=shingles(r["answer"])
        source=shingles(r["source_text"])
        copied=len(answer&source)/max(1,len(answer))
        if copied>=.65:flags.append({"type":"high_source_phrase_overlap","ids":[r["id"]],"ratio":round(copied,3)})
        if r["skill"]=="counterexample" and not re.search(r"\b(hypotetisk|hypotese|mulig|kan|kunne|tenkes)\b",r["answer"].casefold()):
            flags.append({"type":"counterexample_uncertainty_marker_missing","ids":[r["id"]]})
    # Review all rows; flagged rows first, then balanced source/skill ordering.
    flagged={i for f in flags for i in f["ids"]}
    order=sorted(rows,key=lambda r:(r["id"] not in flagged,r["skill"],r["source_id"]))
    return {"format":"aha-academy-draft-triage-v1","mode":"synthetic","drafts":len(rows),
            "skill_counts":dict(Counter(r["skill"] for r in rows)),
            "answer_words":sum(len(words(r["answer"])) for r in rows),
            "flags":flags,"flagged_drafts":len(flagged),"review_order":[r["id"] for r in order],
            "semantic_quality_verified":False,"independent_review":False,"training_approved":0}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--allow-demo",action="store_true")
    a=p.parse_args()
    if not a.allow_demo:p.error("Explicit synthetic opt-in required")
    report=triage(prepare())
    write_private(a.out,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("flags","review_order")},indent=2))
