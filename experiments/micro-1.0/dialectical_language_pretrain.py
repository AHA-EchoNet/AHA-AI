"""Controlled broader synthetic pretraining using the existing Micro model.

Same vocabulary, initialization, architecture, batch size and number of
optimizer steps; report actual token exposure. No test split used to train.
"""
import argparse
import hashlib
import json
import math
import random
from collections import Counter
from pathlib import Path
import torch
from torch import nn
from train import Micro,PRESETS,PROMPT_BOUNDARY,training_parts,encode_document,total_loss
from aha_tokenizer import PAD,checked_trainer_rows,load
from dialectical_language_corpus import family

ARMS=("demo","mixed")
FAMILIES=("demo","practice","grammar","evidence","passage")

def windows(rows,tok,block):
    result={f:[] for f in FAMILIES}
    for row in rows:
        ids=encode_document(training_parts(row,PROMPT_BOUNDARY),tok)
        if len(ids)-1>block:
            raise ValueError("Whole document exceeds context; no truncation")
        result[family(row)].append((ids[:-1],ids[1:]))
    return result

def batch(rows):
    n=max(len(x) for x,y in rows)
    return torch.tensor([x+[PAD]*(n-len(x)) for x,y in rows]),torch.tensor([y+[PAD]*(n-len(y)) for x,y in rows])

def sample(rng,by_family,arm,step):
    if arm not in ARMS:raise ValueError("Unknown arm")
    names=["demo"]*4 if arm=="demo" else [FAMILIES[(4*step+i)%len(FAMILIES)] for i in range(4)]
    return [rng.choice(by_family[f]) for f in names],names

@torch.no_grad()
def evaluate(model,by_family):
    model.eval()
    report={}
    for f,rows in by_family.items():
        loss,tokens=0.,0
        for i in range(0,len(rows),8):
            x,y=batch(rows[i:i+8])
            loss+=float(total_loss(model,x,y))
            tokens+=int((y!=PAD).sum())
        if tokens:
            value=loss/tokens
            if not math.isfinite(value):raise ValueError("Invalid evaluation loss")
            report[f]={"records":len(rows),"tokens":tokens,"loss":value}
    return report

def run(root,tokenizer,out,steps=400,seed=42):
    if out.exists() or not 1<=steps<=1000:raise ValueError("Bounded steps and new output required")
    tok,meta=load(tokenizer)
    cid,mode,train,sha=checked_trainer_rows(root,"train")
    vid,vm,val,_=checked_trainer_rows(root,"validation")
    if mode!="demo" or vm!="demo" or meta["mode"]!="demo" or cid!=vid or meta["corpus_id"]!=cid or meta["train_sha256"]!=sha:
        raise ValueError("Matching synthetic corpus and tokenizer required")
    cfg=PRESETS["wide-insight"]
    tr,va=windows(train,tok,cfg["block"]),windows(val,tok,cfg["block"])
    if any(not tr[f] or not va[f] for f in FAMILIES):raise ValueError("Every family needs train and validation records")
    out.mkdir(parents=True,exist_ok=False)
    reports=[]
    for arm in ARMS:
        torch.manual_seed(seed)
        rng=random.Random(seed)
        model=Micro(tok.vocab_size,**cfg)
        opt=torch.optim.AdamW(model.parameters(),lr=0.0005)
        before=evaluate(model,va)
        counts=Counter();tokens=Counter()
        for step in range(steps):
            model.train()
            selected,names=sample(rng,tr,arm,step)
            x,y=batch(selected)
            for f,(_,target) in zip(names,selected):
                counts[f]+=1;tokens[f]+=len(target)
            opt.zero_grad(set_to_none=True)
            loss=total_loss(model,x,y)/int((y!=PAD).sum())
            if not torch.isfinite(loss):raise ValueError("Nonfinite loss")
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
        after=evaluate(model,va)
        checkpoint=out/(arm+".pt")
        torch.save({"config":model.config,"corpus_id":cid,"mode":"demo",
                    "tokenizer_sha256":hashlib.sha256(Path(tokenizer).read_bytes()).hexdigest(),
                    "quiz_tokenization":PROMPT_BOUNDARY,"state_dict":model.state_dict()},checkpoint)
        report={"arm":arm,"steps":steps,"seed":seed,"batch_size":4,"parameters":sum(p.numel() for p in model.parameters()),
                "sampled_records":dict(counts),"supervised_tokens":dict(tokens),"validation_before":before,"validation_after":after,
                "checkpoint_sha256":hashlib.sha256(checkpoint.read_bytes()).hexdigest()}
        reports.append(report)
        print("MICRO_LANGUAGE_ARM "+json.dumps(report),flush=True)
    (out/"comparison.json").write_text(json.dumps({"mode":"demo","corpus_id":cid,"shared_tokenizer":True,
      "equal_optimizer_steps":True,"equal_token_budget":False,"independent_quality_verified":False,
      "semantic_synthesis_verified":False,"external_model_calls":0,"arms":reports},indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=400)
    a=p.parse_args()
    torch.set_num_threads(2)
    run(a.corpus,a.tokenizer,a.out,a.steps)
