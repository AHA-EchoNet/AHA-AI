"""Bounded synthetic Norwegian reference resolution, with a grammar baseline.

Only controlled, fictional inventories are supported. No real-person gender
inference. The grammar baseline uses explicit noun classes, not names.
"""
import argparse
import hashlib
import json
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F
from candidate_matching import features, BUCKETS, MAX_FEATURES

from reference_grammar import (CLASSES,LEXICON,CLASS_OF,FORMS,REFERENCES,QUESTION,GROUPS,KINDS,
                               Case,cases,parse,result,grammar_baseline)

@lru_cache(maxsize=4096)
def hashed(word):
    return features(word)


def encode(source,question):
    nouns,spans,ref=parse(source,question)
    # The learned model receives the words and reference, not CLASS_OF
    # or gold candidates. Candidate positions are an explicit input.
    return [hashed(noun.casefold()) for noun in nouns],REFERENCES.index(ref)


def tensorize(rows):
    x,r,y=[],[],[]
    for row in rows:
        words,ref=encode(row.source,row.question)
        x.append(words);r.append(ref);y.append(row.gold)
    return torch.tensor(x),torch.tensor(r),torch.tensor(y)


class Resolver(nn.Module):
    def __init__(self):
        super().__init__()
        self.word=nn.Embedding(BUCKETS,32,padding_idx=0)
        self.ref=nn.Embedding(len(REFERENCES),16)
        self.output=nn.Sequential(nn.Linear(80,64),nn.GELU(),nn.Linear(64,3))

    def forward(self,x,r):
        words=F.normalize(self.word(x).sum(dim=-2),dim=-1,eps=1e-6)
        return self.output(torch.cat((words.flatten(1),self.ref(r)),dim=-1))


@torch.no_grad()
def measure(model,rows,data):
    model.eval()
    x,r,y=data
    predicted=model(x,r).argmax(-1).tolist()
    counts=defaultdict(list)
    baseline=defaultdict(list)
    pairs=defaultdict(list)
    false_resolution=0
    for row,index in zip(rows,predicted):
        _,spans,_=parse(row.source,row.question)
        hit=index==row.gold
        counts[row.kind].append(hit)
        expected=result(row.source,spans,row.gold)
        baseline[row.kind].append(grammar_baseline(row.source,row.question)==expected)
        if row.kind in ("unique_first","unique_second"):
            pairs[row.group].append(hit)
        false_resolution+=row.gold==0 and index!=0
    stat=lambda d:{k:{"correct":sum(v),"questions":len(v)} for k,v in sorted(d.items())}
    return {"questions":len(rows),"learned_correct":sum(sum(v) for v in counts.values()),
            "grammar_baseline_correct":sum(sum(v) for v in baseline.values()),
            "learned_by_kind":stat(counts),"baseline_by_kind":stat(baseline),
            "complete_swap_pairs":sum(len(v)==2 and all(v) for v in pairs.values()),
            "swap_pairs":len(pairs),"false_resolutions_on_unanswerable":false_resolution,
            "unanswerable_questions":sum(row.gold==0 for row in rows)}


def train(seed):
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    model=Resolver()
    tr=list(cases("train"));va=list(cases("validation"))
    td=tensorize(tr);vd=tensorize(va)
    rng=torch.Generator().manual_seed(seed)
    opt=torch.optim.AdamW(model.parameters(),lr=.003)
    best=None;state=None
    for step in range(1,401):
        model.train()
        ix=torch.randint(len(tr),(48,),generator=rng)
        x,r,y=(t[ix] for t in td)
        opt.zero_grad(set_to_none=True)
        value=F.cross_entropy(model(x,r),y)
        if not torch.isfinite(value):
            raise ValueError("Nonfinite training loss")
        value.backward();opt.step()
        if step%25==0:
            model.eval()
            with torch.no_grad():
                v=float(F.cross_entropy(model(vd[0],vd[1]),vd[2]))
            if best is None or v<best["validation_loss"]:
                best={"step":step,"validation_loss":v}
                state={k:t.detach().clone() for k,t in model.state_dict().items()}
    model.load_state_dict(state)
    test=list(cases("test"))
    return {"format":"aha-reference-resolution-v1","mode":"synthetic","seed":seed,
            "parameters":sum(p.numel() for p in model.parameters()),"steps":400,
            "training_questions":len(tr),"best":best,
            "validation":measure(model,va,vd),"test":measure(model,test,tensorize(test)),
            "production_ready":False,
            "warning":"Controlled inventory grammar, predeclared noun classes for baseline, no unrestricted pronoun resolution."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,choices=(42,43),required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    report=train(a.seed)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(json.dumps(report,indent=2))
