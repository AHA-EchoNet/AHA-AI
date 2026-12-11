"""Bounded answer-only generation experiment with existing Micro weights.

Synthetic training and pinned canonical benchmark only. No repair, hidden
reference answers, network inference, or production activation.
"""
import argparse
import hashlib
import json
import math
import random
from pathlib import Path
import torch
from torch import nn
from train import total_loss, PROMPT_BOUNDARY
from generate import open_model, generate
from aha_tokenizer import BOS, EOS, PAD

TRAINING=Path(__file__).resolve().parents[1]/"insight-bridge"/"dialectical-synthesis-training.json"
FIXTURE_SHA="6f5c5d93b018296caa92ef4398cda32929efaa8e"
FIELDS=("relation","reason","incoming_quote","contribution","preserved","changed","alternative","open_question","uncertainty")
SUPPRESS=("duplicate","unrelated","insufficient_evidence")
CONTRIBUTE=("new_condition","counterexample","scope_extension","hidden_assumption","new_mechanism","unresolved_tension")

def norm(s):
    return " ".join(s.casefold().split())

def fixture_inputs(path):
    raw=Path(path).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=FIXTURE_SHA:
        raise ValueError("Canonical fixture hash mismatch")
    data=json.loads(raw)
    if data["mode"]!="synthetic" or len(data["cases"])!=12:
        raise ValueError("Fixed synthetic fixture required")
    return [{"previous_statement":c["prior"],"new_source":c["incoming"]} for c in data["cases"]]

def training_cases(evaluation, path=TRAINING):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data["format"]!="aha-micro-synthesis-training-v1" or data["mode"]!="synthetic":
        raise ValueError("Synthetic training fixture required")
    seen={norm(s) for item in evaluation for s in item.values()}
    ids=set()
    rows=data["cases"]
    for row in rows:
        if row["id"] in ids or set(row["input"])!={"previous_statement","new_source"}:
            raise ValueError("Duplicate or invalid training record")
        ids.add(row["id"])
        for s in row["input"].values():
            if not isinstance(s,str) or not s.strip() or norm(s) in seen:
                raise ValueError("Repeated training or evaluation text")
            seen.add(norm(s))
        d=row["decision"]
        if set(d)!=set(FIELDS) or d["relation"] not in SUPPRESS+CONTRIBUTE:
            raise ValueError("Invalid authored decision")
        if any(not isinstance(d[k],str) or not d[k].strip() for k in ("reason","uncertainty")):
            raise ValueError("Missing rationale")
        if d["relation"] in SUPPRESS:
            if any(d[k] is not None for k in FIELDS[2:8]):
                raise ValueError("Suppression must have null draft")
        else:
            if any(not isinstance(d[k],str) or not d[k].strip() for k in FIELDS[2:8]):
                raise ValueError("Missing contribution field")
            q=d["incoming_quote"]
            source=row["input"]["new_source"]
            offset=source.find(q)
            if len(q)<12 or offset<0 or source.find(q,offset+1)>=0 or not d["open_question"].endswith("?"):
                raise ValueError("Invalid authored quote or question")
    if len(rows)!=12 or sum(r["decision"]["relation"] in CONTRIBUTE for r in rows)!=6:
        raise ValueError("Expected balanced twelve-record training set")
    return rows

def prompt_for(data):
    if set(data)!={"previous_statement","new_source"} or any(not isinstance(v,str) or not v.strip() for v in data.values()):
        raise ValueError("Invalid model input")
    return "Tidligere påstand: "+data["previous_statement"]+"\nNy fiktiv kilde: "+data["new_source"]+"\nVurder ny innsikt eller avstå. Returner JSON.\nSvar:"

def target_text(decision):
    return json.dumps({k:decision[k] for k in FIELDS},ensure_ascii=False,separators=(",",":"))

def answer_window(row,tok,block):
    prompt=[BOS]+tok.encode(prompt_for(row["input"]))
    answer=tok.encode(target_text(row["decision"]))+[EOS]
    seq=prompt+answer
    if len(seq)-1>block:
        raise ValueError("Training exceeds context; no truncation")
    return seq[:-1],[PAD]*(len(prompt)-1)+answer

def pack(rows):
    width=max(len(x) for x,y in rows)
    return (torch.tensor([x+[PAD]*(width-len(x)) for x,y in rows]),
            torch.tensor([y+[PAD]*(width-len(y)) for x,y in rows]))

@torch.no_grad()
def loss_on(model,rows):
    model.eval()
    loss,count=0.,0
    for row in rows:
        x,y=pack([row])
        loss+=float(total_loss(model,x,y))
        count+=int((y!=PAD).sum())
    return loss/count

def train(checkpoint,tokenizer,fixture,out,steps):
    if not 1<=steps<=600 or out.exists():
        raise ValueError("Fixed bounded training and new output required")
    torch.manual_seed(42)
    rng=random.Random(42)
    model,tok,meta=open_model(checkpoint,tokenizer)
    if meta["mode"]!="demo":
        raise ValueError("Synthetic checkpoint required")
    rows=training_cases(fixture_inputs(fixture))
    windows=[answer_window(r,tok,model.config["block"]) for r in rows]
    pos=[w for r,w in zip(rows,windows) if r["decision"]["relation"] in CONTRIBUTE]
    neg=[w for r,w in zip(rows,windows) if r["decision"]["relation"] in SUPPRESS]
    initial=loss_on(model,windows)
    opt=torch.optim.AdamW(model.parameters(),lr=0.0005)
    for step in range(steps):
        model.train()
        x,y=pack([rng.choice(pos),rng.choice(neg)])
        opt.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/int((y!=PAD).sum())
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
    final=loss_on(model,windows)
    if not math.isfinite(final):
        raise RuntimeError("Nonfinite final loss")
    out.mkdir(parents=True,exist_ok=False)
    trained=out/"micro-synthesis.pt"
    torch.save({"config":model.config,"corpus_id":meta["corpus_id"],"mode":"demo",
                "tokenizer_sha256":hashlib.sha256(Path(tokenizer).read_bytes()).hexdigest(),
                "quiz_tokenization":PROMPT_BOUNDARY,"state_dict":model.state_dict()},trained)
    restored,_,_=open_model(trained,tokenizer)
    x,_=pack(windows[:1])
    model.eval()
    with torch.no_grad():
        if not torch.equal(model(x),restored(x)):
            raise RuntimeError("Checkpoint reload failed")
    report={"mode":"synthetic","training_cases":len(rows),"steps":steps,"seed":42,
            "objective":"answer_tokens_only","initial_training_loss":initial,"final_training_loss":final,
            "training_sha256":hashlib.sha256(TRAINING.read_bytes()).hexdigest(),
            "base_sha256":hashlib.sha256(Path(checkpoint).read_bytes()).hexdigest(),
            "trained_sha256":hashlib.sha256(trained.read_bytes()).hexdigest(),
            "independent_quality_verified":False,"external_model_calls":0,"canonical_write":False}
    (out/"training-report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("MICRO_SYNTHESIS_TRAIN "+json.dumps(report),flush=True)

def infer(checkpoint,tokenizer,fixture,data):
    if data not in fixture_inputs(fixture):
        raise ValueError("Only exact pinned synthetic benchmark input")
    model,tok,meta=open_model(checkpoint,tokenizer)
    if meta["mode"]!="demo":
        raise ValueError("Synthetic checkpoint required")
    prompt=prompt_for(data)
    n=1+len(tok.encode(prompt))
    budget=min(768,model.config["block"]-n+1)
    if budget<1:
        raise ValueError("No remaining context; no truncation")
    result=generate(model,tok,prompt,count=budget,temperature=0)
    # The last token may be predicted from a full context, never a truncated one.
    complete=result["stop"]=="eos" and result["valid_utf8"]
    return {"status":"completed" if complete else "incomplete",
            "output_text":result["continuation"],"generated_tokens":result["generated_tokens"],
            "prompt_tokens":n,"stop":result["stop"],"valid_utf8":result["valid_utf8"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("train","infer"))
    p.add_argument("checkpoint",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("fixture",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--steps",type=int,default=300)
    a=p.parse_args()
    torch.set_num_threads(2)
    if a.mode=="train":
        if a.out is None: raise ValueError("Output directory required")
        train(a.checkpoint,a.tokenizer,a.fixture,a.out,a.steps)
    else:
        import sys
        raw=sys.stdin.read(32001)
        if len(raw)>32000 or a.out is not None: raise ValueError("Invalid inference request")
        print(json.dumps(infer(a.checkpoint,a.tokenizer,a.fixture,json.loads(raw)),ensure_ascii=False))

if __name__=="__main__":
    main()
