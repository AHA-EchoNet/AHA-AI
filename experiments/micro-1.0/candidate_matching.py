"""Synthetic candidate matching, separate from the generative Micro model."""
import argparse
import hashlib
import itertools
import json
import random
import re
from pathlib import Path
from dataclasses import dataclass
from collections import defaultdict

import torch
from torch import nn
from torch.nn import functional as F

NAMES={
    "train":("Anna","Bente","Carl","Dina","Erik","Frida","Gunnar","Hedda"),
    "validation":("Inga","Johan","Kari","Lars","Maja","Nils","Oline","Petter"),
    "test":("Ragna","Siv","Tore","Unni","Viggo","Wenche","Yngve","Åse"),
}
PATTERNS={
    "train":("{name} fikk {field} «{value}».","For {name} ble {field} registrert som «{value}»."),
    "validation":("{name} har {field} «{value}».",),
    "test":("«{value}» står som {field} for {name}.","I notisen er {field} til {name} «{value}»."),
}
GROUPS={"train":96,"validation":24,"test":24}
FIELDS=("kode","merke")
VALUES=("oker","safir")
BUCKETS=512
MAX_WORDS=18
MAX_FEATURES=32

@dataclass(frozen=True)
class Case:
    group: str
    variant: int
    kind: str
    entity: str
    field: str
    statements: tuple
    values: tuple
    matches: tuple
    answer: str


def cases(split):
    rng=random.Random({"train":140,"validation":141,"test":142}[split])
    triples=list(itertools.permutations(NAMES[split],3))
    rng.shuffle(triples)
    for i,(a,b,c) in enumerate(triples[:GROUPS[split]]):
        field,other=FIELDS if i%2==0 else FIELDS[::-1]
        patterns=PATTERNS[split]
        template=patterns[i%len(patterns)]
        group=f"{split}:{i}"
        for variant,values in enumerate((VALUES,VALUES[::-1])):
            def sentence(name,value):
                return template.format(name=name,field=field,value=value)
            statements=(sentence(a,values[0]),sentence(b,values[1]))
            for kind,entity,asked,matches,answer in (
                ("first",a,field,(1,0),values[0]),
                ("second",b,field,(0,1),values[1]),
                ("absent_person",c,field,(0,0),"ukjent"),
                ("absent_field",a,other,(0,0),"ukjent"),
                ("conflict",a,field,(1,1),"ukjent"),
            ):
                actual=statements if kind!="conflict" else (sentence(a,values[0]),sentence(a,values[1]))
                yield Case(group,variant,kind,entity,asked,actual,values,matches,answer)


def features(word):
    # Fixed character n-gram hashing, no vocabulary fit on held-out data.
    word="^"+word.casefold()+"$"
    parts=[word]+[word[i:i+n] for n in (1,2,3) for i in range(len(word)-n+1)]
    ids=[1+int.from_bytes(hashlib.sha256(p.encode()).digest()[:4],"big")%(BUCKETS-1)
         for p in parts[:MAX_FEATURES]]
    return ids+[0]*(MAX_FEATURES-len(ids))


def words(text):
    return re.findall(r"[^\W\d_]+",text,flags=re.UNICODE)


def pack(case):
    query=[features(case.entity),features(case.field)]
    candidates=[]
    for statement,value in zip(case.statements,case.values):
        if statement.count("«"+value+"»")!=1:
            raise ValueError("Candidate value must have an exact source anchor")
        tokens=words(statement)
        if not 1<=len(tokens)<=MAX_WORDS:
            raise ValueError("Statement outside fixture bounds")
        candidates.append([features(w) for w in tokens]+[[0]*MAX_FEATURES]*(MAX_WORDS-len(tokens)))
    return query,candidates,case.matches


class Matcher(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding=nn.Embedding(BUCKETS,48,padding_idx=0)
        self.score=nn.Sequential(nn.Linear(4,32),nn.GELU(),nn.Linear(32,1))

    def encode(self,x):
        return F.normalize(self.embedding(x).sum(dim=-2),dim=-1,eps=1e-6)

    def forward(self,q,x):
        query=self.encode(q)
        candidate=self.encode(x)
        # One learned shared lexical encoder; no direct string comparison
        # or gold entity/field metadata for the candidate statements.
        sim=torch.einsum("bqd,bcwd->bcqw",query,candidate)
        sim=sim.masked_fill(~x.ne(0).any(dim=-1).unsqueeze(2),-1.)
        best=sim.max(dim=-1).values
        second=sim.topk(2,dim=-1).values[...,1]
        return self.score(torch.cat((best,second),dim=-1)).squeeze(-1)


def tensorize(rows):
    q,x,y=zip(*(pack(row) for row in rows))
    return torch.tensor(q),torch.tensor(x),torch.tensor(y,dtype=torch.float32)


def choose(values,probabilities):
    if len(values)!=len(probabilities):
        raise ValueError("Candidate score mismatch")
    selected=[i for i,p in enumerate(probabilities) if p>=0.5]
    # Missing source, no match, or conflicting candidate hits: abstain.
    return values[selected[0]] if len(selected)==1 else "ukjent"


@torch.no_grad()
def evaluate(model,rows,data):
    model.eval()
    q,x,y=data
    predicted=[]
    for start in range(0,len(rows),64):
        predicted.extend(model(q[start:start+64],x[start:start+64]).sigmoid().tolist())
    hits=defaultdict(list)
    pairs=defaultdict(list)
    match_correct=0
    answerability_correct=0
    for row,probs in zip(rows,predicted):
        answer=choose(row.values,probs)
        correct=answer==row.answer
        hits[row.kind].append(correct)
        if row.kind in ("first","second"):
            pairs[row.group,row.kind].append(correct)
        match_correct+=sum((p>=.5)==bool(g) for p,g in zip(probs,row.matches))
        answerability_correct+=(answer!="ukjent")== (row.answer!="ukjent")
    return {"questions":len(rows),"correct":sum(sum(v) for v in hits.values()),
            "answerability_correct":answerability_correct,
            "candidate_match_correct":match_correct,"candidate_match_total":len(rows)*2,
            "complete_contrast_pairs":sum(all(v) and len(v)==2 for v in pairs.values()),
            "contrast_pairs":len(pairs),
            "kinds":{k:{"correct":sum(v),"questions":len(v)} for k,v in sorted(hits.items())},
            "no_source_correct_by_rule":sum(choose((),())=="ukjent" for _ in rows)}


def train(seed):
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    model=Matcher()
    train_rows=list(cases("train"))
    val_rows=list(cases("validation"))
    tr=tensorize(train_rows)
    va=tensorize(val_rows)
    opt=torch.optim.AdamW(model.parameters(),lr=.003)
    rng=torch.Generator().manual_seed(seed)
    best=None
    weights=None
    # Freeze selection to validation candidate BCE, never test.
    for step in range(1,601):
        model.train()
        indices=torch.randint(len(train_rows),(48,),generator=rng)
        q,x,y=(t[indices] for t in tr)
        opt.zero_grad(set_to_none=True)
        loss=F.binary_cross_entropy_with_logits(model(q,x),y)
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite training loss")
        loss.backward()
        opt.step()
        if step%50==0:
            model.eval()
            with torch.no_grad():
                value=float(F.binary_cross_entropy_with_logits(model(va[0],va[1]),va[2]))
            if best is None or value<best["validation_loss"]:
                best={"step":step,"validation_loss":value}
                weights={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(weights)
    validation=evaluate(model,val_rows,va)
    test_rows=list(cases("test"))
    test=evaluate(model,test_rows,tensorize(test_rows))
    return {"format":"aha-candidate-matching-v1","mode":"synthetic","seed":seed,
            "parameters":sum(p.numel() for p in model.parameters()),
            "training_questions":len(train_rows),"steps":600,"best":best,
            "validation":validation,"test":test,"production_ready":False,
            "warning":"Annotated query keys and candidate values supplied. Learned matching, not free-text comprehension. No-source abstention is a rule."}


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
