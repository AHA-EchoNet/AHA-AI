"""Extend the original synthetic Academy pilot with new topic groups.

No evaluation source is added to the authoring queue. All drafts remain pending.
"""
import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path
from academy_pilot import attach,PILOT
from dialectical_language_corpus import passage_rows,group_for
from freeze_corpus import freeze
from knowledge import fingerprint,split_for
from training_academy import make_briefs,write_private
from academy_draft_quality import triage

HERE=Path(__file__).parent/"examples"
SOURCES=HERE/"academy-domain-sources-1.3.json"
DRAFTS=HERE/"academy-domain-drafts-1.3.json"
EVIDENCE_SOURCES=HERE/"academy-evidence-sources-1.5.json"
EVIDENCE_DRAFTS=HERE/"academy-evidence-drafts-1.5.json"
HYPOTHESIS_SOURCES=HERE/"academy-hypothesis-sources-1.6.json"
HYPOTHESIS_DRAFTS=HERE/"academy-hypothesis-drafts-1.6.json"

def domain_rows(path=SOURCES,expected_count=12,revision="academy-domain-v1.3"):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format")!="aha-academy-domain-sources-v1" or data.get("mode")!="synthetic":
        raise ValueError("Synthetic domain sources required")
    rows=data["sources"]
    if len(rows)!=expected_count or len({r["id"] for r in rows})!=expected_count or len({r["domain"] for r in rows})!=expected_count:
        raise ValueError("Unexpected source or domain count")
    seen=set()
    for r in rows:
        if set(r)!={"id","domain","text"} or "fiktiv" not in r["text"] or len(r["text"])<180:
            raise ValueError("Invalid fictional source")
        fp=fingerprint(r["text"])
        if fp in seen:raise ValueError("Duplicate source")
        seen.add(fp)
        key="academy-domain:"+r["id"]
        group=group_for(key,"train")
        yield {"id":key+":text","kind":"writing","title":r["domain"],"language":"nb",
               "group_id":group,"canonical_fact_ids":["synthetic:"+key],"approved":True,"public_content":True,
               "source":{"url":"https://example.invalid/aha-academy/"+r["id"],"revision":revision,
                         "rights":"Original synthetic fixture; demo only","reviewer":"development-authored, not independent"},
               "content":{"text":r["text"]}}

def prepare():
    original=list(passage_rows())
    extra=list(domain_rows())+list(domain_rows(EVIDENCE_SOURCES,4))+list(domain_rows(HYPOTHESIS_SOURCES,6,"academy-hypothesis-v1.6"))
    if len({r["id"] for r in extra})!=22 or len({r["group_id"] for r in extra})!=22 or len({fingerprint(r["content"]["text"]) for r in extra})!=22:
        raise ValueError("Expanded domain identity collision")
    old_groups={r["group_id"] for r in original}
    if any(r["group_id"] in old_groups or split_for(r["group_id"])!="train" for r in extra):
        raise ValueError("Domain split collision")
    old_texts={fingerprint(r["content"]["text"]) for r in original if r["kind"]=="writing"}
    if any(fingerprint(r["content"]["text"]) in old_texts for r in extra):
        raise ValueError("Duplicate of original source")
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);raw=root/"sources.jsonl"
        raw.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in original+extra),encoding="utf-8")
        frozen=root/"corpus";manifest=freeze([raw],frozen,demo=True)
        if manifest["splits"]["validation"]["records"]!=12 or manifest["splits"]["test"]["records"]!=12:
            raise ValueError("Unexpected change to held-out record counts")
        b=make_briefs(frozen,limit=100,allow_demo=True)
        old=json.loads(PILOT.read_text(encoding="utf-8"))
        new=json.loads(DRAFTS.read_text(encoding="utf-8"))
        evidence=json.loads(EVIDENCE_DRAFTS.read_text(encoding="utf-8"))
        hypotheses=json.loads(HYPOTHESIS_DRAFTS.read_text(encoding="utf-8"))
        for k in ("format","mode","status"):
            if new[k]!=old[k] or evidence[k]!=old[k] or hypotheses[k]!=old[k]:raise ValueError("Draft format mismatch")
        result=attach(b,{**old,"examples":old["examples"]+new["examples"]+evidence["examples"]+hypotheses["examples"]},expected_count=38)
        return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--allow-demo",action="store_true")
    a=p.parse_args()
    if not a.allow_demo:p.error("Explicit synthetic opt-in required")
    bundle=prepare();report=triage(bundle)
    write_private(a.out,{"bundle":bundle,"triage":report})
    print("ACADEMY_EXPANSION "+json.dumps({"draft_examples":bundle["draft_examples"],
      "selected_sources":bundle["selected_sources"],"skill_counts":report["skill_counts"],
      "answer_words":report["answer_words"],"flagged_drafts":report["flagged_drafts"],
      "approved_examples":0,"independent_review":False,"training_started":False}))
