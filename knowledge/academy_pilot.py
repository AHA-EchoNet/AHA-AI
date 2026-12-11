"""Prepare completed synthetic authoring drafts, never approve or train them."""
import argparse
import json
import tempfile
from pathlib import Path
from collections import Counter
from dialectical_language_corpus import passage_rows
from freeze_corpus import freeze
from knowledge import clean, fingerprint
from training_academy import make_briefs, write_private, TASKS

PILOT=Path(__file__).parent/"examples"/"academy-reasoning-pilot-1.0.json"
FIELDS={"source_id","skill","question","answer","explanation","evidence_quotes","author","reviewer",
        "training_approved","redistribution_approved","public_content"}

def attach(bundle,pilot,expected_count=16):
    if bundle["mode"]!="demo" or pilot.get("format")!="aha-academy-pilot-v1" or pilot.get("mode")!="synthetic" or pilot.get("status")!="authored_drafts_pending_independent_review":
        raise ValueError("Synthetic pending drafts only")
    lookup={(b["source_id"],b["skill"]):b for b in bundle["briefs"]}
    keys=set();questions=set();coverage=Counter();selected=[]
    for e in pilot["examples"]:
        if set(e)!=FIELDS or e["reviewer"]!="" or any(e[k] is not False for k in ("training_approved","redistribution_approved","public_content")):
            raise ValueError("Invalid or preapproved pilot draft")
        key=(e["source_id"],e["skill"])
        if key in keys or key not in lookup:raise ValueError("Unknown or duplicate pilot brief")
        keys.add(key);b=lookup[key]
        if any(b[k] is not False for k in ("training_approved","redistribution_approved","public_content")):
            raise ValueError("Unexpected preapproved brief")
        q,a,x=(clean(e[k]) for k in ("question","answer","explanation"))
        if min(len(q),len(x))<20 or len(a)<25 or not clean(e["author"]) or q==a or a.casefold()==b["source_text"].casefold():
            raise ValueError("Trivial or incomplete draft")
        fp=fingerprint(q)
        if fp in questions:raise ValueError("Duplicate question")
        questions.add(fp)
        quotes=e["evidence_quotes"]
        if not isinstance(quotes,list) or not 1<=len(quotes)<=5 or any(not isinstance(v,str) or len(v)<12 or b["source_text"].count(v)!=1 for v in quotes) or len(set(quotes))!=len(quotes):
            raise ValueError("Unbound evidence quote")
        selected.append({**b,**e,"checks":{k:False for k in b["checks"]}})
        coverage[e["source_id"]]+=1
    expected_sources={b["source_id"] for b in bundle["briefs"]}
    if set(coverage)!=expected_sources or len(coverage)!=expected_count or any(n!=len(TASKS) for n in coverage.values()):
        raise ValueError("Expected complete training skill groups")
    return {**bundle,"selected_sources":len(coverage),"briefs":selected,"approved_examples":0,
            "draft_examples":len(selected),"independent_review":False}

def prepare(pilot=PILOT):
    # Use exactly the previously frozen passage families. No real/private data.
    with tempfile.TemporaryDirectory() as td:
        base=Path(td)
        raw=base/"passages.jsonl"
        raw.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in passage_rows()),encoding="utf-8")
        root=base/"corpus"
        freeze([raw],root,demo=True)
        b=make_briefs(root,limit=100,allow_demo=True)
        return attach(b,json.loads(Path(pilot).read_text(encoding="utf-8")))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--allow-demo",action="store_true")
    a=p.parse_args()
    if not a.allow_demo:p.error("Explicit synthetic opt-in required")
    b=prepare()
    write_private(a.out,b)
    print(json.dumps({"draft_examples":b["draft_examples"],"selected_sources":b["selected_sources"],
                      "by_skill":dict(Counter(r["skill"] for r in b["briefs"])),
                      "approved_examples":0,"independent_review":False,"training_started":False}))
