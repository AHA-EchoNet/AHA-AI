"""Local authoring queue for source-grounded training material.

Uses the existing frozen corpus. Reads ONLY trainer/train.jsonl and its manifest.
A brief is not a training example. Never infer approval or call a model.
"""
import argparse
import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from aha_tokenizer import checked_trainer_rows
from library_readiness import private_destination
from knowledge import clean, normalize, fingerprint, split_for

TASKS={
    "explain":"Forklar et sentralt begrep eller en sammenheng med egne ord.",
    "mechanism":"Skill observert sammenheng fra mulig mekanisme; forklar hva kilden faktisk støtter.",
    "counterexample":"Formuler et mulig moteksempel eller en avgrensning, tydelig merket som hypotese.",
    "alternative":"Formuler en alternativ forklaring og hva som kunne skille den fra hovedforklaringen.",
    "source_critique":"Skill dokumentert opplysning fra antakelse; identifiser hva som mangler av belegg.",
    "productive_question":"Lag et faglig spørsmål som åpner for ny undersøkelse, ikke bare gjenfortelling.",
}
MAX_SOURCES=1000
MAX_TEXT=12000

def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def train_rows(root, allow_demo=False):
    cid,mode,rows,_=checked_trainer_rows(root,"train")
    if mode!="reviewed" and not (mode=="demo" and allow_demo):
        raise ValueError("Reviewed corpus or explicit synthetic opt-in required")
    if len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Duplicate source ID")
    for r in rows:
        if split_for(r["group_id"])!="train" or fingerprint(r["text"])!=r["fingerprint"]:
            raise ValueError("Source grouping or fingerprint mismatch")
        if mode=="reviewed" and not r.get("canonical_fact_ids"):
            raise ValueError("Missing reviewed fact IDs")
    return cid,mode,rows

def brief_id(cid,row,skill):
    return sha(cid+"\n"+row["id"]+"\n"+skill)

def make_briefs(root,limit=100,allow_demo=False):
    if type(limit) is not int or not 1<=limit<=MAX_SOURCES:
        raise ValueError("Source limit")
    cid,mode,rows=train_rows(root,allow_demo)
    # Do not recycle quiz answers as source prose.
    eligible=[r for r in rows if r["kind"] in ("writing","subject","place","language")
              and 80<=len(r["text"])<=MAX_TEXT]
    # Round robin across source kinds and unique groups to reduce concentration.
    groups={}
    for r in sorted(eligible,key=lambda r:(r["kind"],r["group_id"],r["id"])):
        groups.setdefault(r["kind"],{}).setdefault(r["group_id"],[]).append(r)
    selected=[]
    while len(selected)<limit:
        progress=False
        for kind in sorted(groups):
            for group in list(sorted(groups[kind])):
                bucket=groups[kind][group]
                if bucket and len(selected)<limit:
                    selected.append(bucket.pop(0));progress=True
        if not progress:break
    briefs=[]
    for r in selected:
        for skill,instruction in TASKS.items():
            briefs.append({"id":brief_id(cid,r,skill),"corpus_id":cid,"source_id":r["id"],
                "source_sha256":sha(r["text"]),"group_id":r["group_id"],"skill":skill,
                "instruction":instruction,"source_text":r["text"],"source":r["source"],
                "question":"","answer":"","explanation":"","evidence_quotes":[],
                "author":"","reviewer":"","training_approved":False,
                "redistribution_approved":False,"public_content":False,
                "checks":{"grounded":False,"nontrivial":False,"uncertainty_calibrated":False,
                          "language_reviewed":False,"rights_reviewed":False}})
    return {"format":"aha-academy-authoring-v1","mode":mode,"corpus_id":cid,
            "selected_sources":len(selected),"briefs":briefs,"approved_examples":0}

def write_private(path, data):
    p=private_destination(path)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write("\n")

def approved_rows(root,bundle,allow_demo=False):
    cid,mode,rows=train_rows(root,allow_demo)
    if bundle.get("format")!="aha-academy-authoring-v1" or bundle.get("mode")!=mode or bundle.get("corpus_id")!=cid:
        raise ValueError("Authoring corpus mismatch")
    available={r["id"]:r for r in rows}
    seen=set();questions=set();output=[]
    for b in bundle["briefs"]:
        r=available.get(b["source_id"])
        if r is None or r["kind"]=="quiz" or b["skill"] not in TASKS:
            raise ValueError("Unknown source or skill")
        if (b["id"]!=brief_id(cid,r,b["skill"]) or b["id"] in seen or b["corpus_id"]!=cid or
            b["source_sha256"]!=sha(r["text"]) or b["source_text"]!=r["text"] or
            b["source"]!=r["source"] or b["group_id"]!=r["group_id"] or b["instruction"]!=TASKS[b["skill"]]):
            raise ValueError("Brief identity or source mismatch")
        seen.add(b["id"])
        flags=[b.get(k) for k in ("training_approved","redistribution_approved","public_content")]
        if flags==[False]*3:continue
        if flags!=[True]*3 or any(v is not True for v in flags):
            raise ValueError("Partial approval")
        checks=b["checks"]
        if set(checks)!={"grounded","nontrivial","uncertainty_calibrated","language_reviewed","rights_reviewed"} or any(v is not True for v in checks.values()):
            raise ValueError("Review incomplete")
        author,reviewer=clean(b["author"]),clean(b["reviewer"])
        if author.casefold()==reviewer.casefold():raise ValueError("Separate reviewer required")
        q,a,e=(clean(b[k]) for k in ("question","answer","explanation"))
        if len(q)<20 or len(a)<25 or len(e)<20 or q==a or a.casefold()==r["text"].casefold():
            raise ValueError("Trivial or copied response")
        quotes=b["evidence_quotes"]
        if not isinstance(quotes,list) or not 1<=len(quotes)<=5 or len(set(quotes))!=len(quotes):
            raise ValueError("Exact supporting quotes required")
        for quote in quotes:
            if not isinstance(quote,str) or len(quote)<12 or r["text"].count(quote)!=1:
                raise ValueError("Unsupported or ambiguous quote")
        key=fingerprint(q)
        if key in questions:raise ValueError("Duplicate authored question")
        questions.add(key)
        # Retain original group and all fact IDs. No new unreviewed factual IDs.
        # The derivative is conditioned on the exact source text, not hidden answers.
        row={"id":"academy:"+b["id"],"kind":"quiz","language":r["language"],
             "title":r["title"]+" – "+b["skill"],"group_id":r["group_id"],
             "canonical_fact_ids":r.get("canonical_fact_ids",[]),
             "approved":True,"public_content":True,
             "source":{**r["source"],"reviewer":reviewer},
             "content":{"question":"Kilde: "+r["text"]+" Spørsmål: "+q,"answer":a,
                        "explanation":e+" Kildebelegg: "+" | ".join(quotes)}}
        normalize(row)
        output.append(row)
    if not output:raise ValueError("No explicitly reviewed derivatives")
    return output

def export(root,bundle,out,allow_demo=False):
    rows=approved_rows(root,bundle,allow_demo)
    p=private_destination(out)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        for r in rows:f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n")
    return {"exported":len(rows),"mode":bundle["mode"],"split":"train","training_started":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    for cmd in ("prepare","export"):
        s=sub.add_parser(cmd);s.add_argument("corpus",type=Path)
        s.add_argument("--out",type=Path,required=True);s.add_argument("--allow-demo",action="store_true")
        if cmd=="prepare":s.add_argument("--limit",type=int,default=100)
        else:s.add_argument("--bundle",type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="prepare":
        b=make_briefs(a.corpus,a.limit,a.allow_demo);write_private(a.out,b)
        result={"selected_sources":b["selected_sources"],"briefs":len(b["briefs"]),"approved_examples":0}
    else:result=export(a.corpus,json.loads(a.bundle.read_text(encoding="utf-8")),a.out,a.allow_demo)
    print(json.dumps(result,indent=2))
