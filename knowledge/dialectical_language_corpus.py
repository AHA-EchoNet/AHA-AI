"""Assemble existing synthetic language families and authored passages.

Uses the existing freeze/rights/group pipeline, never private imports.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
from knowledge import normalize, split_for
from freeze_corpus import freeze
import norwegian_practice
import norwegian_grammar
import norwegian_evidence_v2

HERE=Path(__file__).resolve().parent
PASSAGES=HERE/"examples"/"dialectical-language-passages.json"
DEMO=HERE/"examples"/"demo.jsonl"
GENERATORS=(("practice",norwegian_practice.records),("grammar",norwegian_grammar.records),
            ("evidence",norwegian_evidence_v2.records))

def group_for(key,split):
    for i in range(10000):
        group=f"dialectical-language-v1:{key}:{i}"
        if split_for(group)==split:
            return group
    raise ValueError("Could not assign group")

def passage_rows(path=PASSAGES):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format")!="aha-language-passages-v1" or data.get("mode")!="synthetic":
        raise ValueError("Synthetic passages required")
    counts=Counter(p["split"] for p in data["passages"])
    if counts!={"train":16,"validation":4,"test":4} or len({p["id"] for p in data["passages"]})!=24:
        raise ValueError("Unexpected passage split")
    for p in data["passages"]:
        if len(p["qa"])!=2 or "oppdiktet" not in p["text"] or set(p)!={"id","split","text","qa"}:
            raise ValueError("Invalid authored passage")
        key=p["id"]
        base={"language":"nb","title":"Sammenhengende språkøvelse "+key,"group_id":group_for(key,p["split"]),
              "approved":True,"public_content":True,"canonical_fact_ids":["synthetic-language:"+key],
              "source":{"url":"https://example.invalid/aha-language/"+key,"revision":"language-passage-v1",
                        "rights":"Original synthetic fixture; demo only","reviewer":"development-authored, not independent"}}
        yield {**base,"id":"passage:"+key+":text","kind":"writing","content":{"text":p["text"]}}
        for i,qa in enumerate(p["qa"]):
            yield {**base,"id":f"passage:{key}:quiz:{i}","kind":"quiz",
                   "content":{"question":p["text"]+" Spørsmål: "+qa["question"],"answer":qa["answer"],
                              "explanation":"Svaret bygger på den fiktive teksten."}}

def family(row):
    rid=row["id"]
    if rid.startswith("demo-"):return "demo"
    if rid.startswith("practice:"):return "practice"
    if rid.startswith("grammar:evidence-v2:"):return "evidence"
    if rid.startswith("grammar:"):return "grammar"
    if rid.startswith("passage:"):return "passage"
    raise ValueError("Unexpected synthetic record family: "+rid)

def assemble(out):
    out=Path(out)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True,exist_ok=False)
    inputs=[DEMO]
    inventory={}
    for name,generate in (*GENERATORS,("passage",passage_rows)):
        rows=list(generate())
        if not rows or any(family(r)!=name for r in rows):raise ValueError("Invalid family")
        p=out/(name+".jsonl")
        with p.open("x",encoding="utf-8") as handle:
            for row in rows:
                normalize(row)
                handle.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
        inputs.append(p)
        inventory[name]=len(rows)
    manifest=freeze(inputs,out/"corpus",demo=True)
    report={"mode":"demo","generated_records":inventory,"corpus_id":manifest["corpus_id"],
            "splits":manifest["splits"],"independent_quality_verified":False}
    (out/"inventory.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(json.dumps(assemble(p.parse_args().out),indent=2))
