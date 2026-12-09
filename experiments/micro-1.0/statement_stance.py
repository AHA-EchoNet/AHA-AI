"""Learn statement stance and aggregate explicit synthetic corrections."""
import argparse
import itertools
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

LABELS=("irrelevant","affirmed","denied","uncertain","correct_affirmed","correct_denied")
WORD=re.compile(r"[^\W\d_]+",re.UNICODE)
QUESTION=re.compile(r"Har ([^\W\d_]+) (kode|merke) ([^\W\d_]+)\?",re.IGNORECASE)
MAX_WORDS=24
NAMES={
    "train":("Ada","Bjarne","Cato","Disa","Ellen","Falk","Grete","Hans"),
    "validation":("Iben","Jorun","Kalle","Liv","Magne","Nora","Odin","Pernille"),
    "test":("Rakel","Sjur","Toril","Ulrik","Vanja","Willy","Ylva","Ådne"),
}
VALUES={"train":("bronse","rubin"),"validation":("oker","sølv"),"test":("jade","rav")}
PATTERNS={
    "train":(
        ("{p} har {f} {v}.","{p} har ikke {f} {v}.",
         "Det er usikkert om {p} har {f} {v}.",
         "Rettelse: {p} har {f} {v}.","Rettelse: {p} har ikke {f} {v}."),
        ("{f} for {p} er {v}.","{f} for {p} er ikke {v}.",
         "Kanskje er {f} for {p} {v}.",
         "Rettelse: {f} for {p} er {v}.","Rettelse: {f} for {p} er ikke {v}."),
    ),
    "validation":((
        "For {p} er {f} {v}.","For {p} er {f} ikke {v}.",
        "Kanskje har {p} {f} {v}.",
        "Rettelse: For {p} er {f} {v}.","Rettelse: For {p} er {f} ikke {v}.",
    ),),
    "test":((
        "I notisen har {p} {f} {v}.","I notisen har {p} ikke {f} {v}.",
        "Usikkert: {p} kan ha {f} {v}.",
        "Rettelse: I notisen har {p} {f} {v}.","Rettelse: I notisen har {p} ikke {f} {v}.",
    ),(
        "{v} er {f} til {p}.","{v} er ikke {f} til {p}.",
        "Kanskje er {v} {f} til {p}.",
        "Rettelse: {v} er {f} til {p}.","Rettelse: {v} er ikke {f} til {p}.",
    )),
}
GROUPS={"train":96,"validation":24,"test":24}
# Each tuple lists stance indices in chronological order. 0 is a distractor.
SCENARIOS={
    "affirm":((0,1),"supported"),
    "deny":((2,0),"refuted"),
    "uncertain":((0,3),"unknown"),
    "missing":((0,0),"unknown"),
    "conflict":((1,2),"conflict"),
    "reverse_conflict":((2,1),"conflict"),
    "correct_positive":((2,4),"supported"),
    "correct_negative":((1,5),"refuted"),
    "uncertain_after_fact":((1,3),"supported"),
    "conflict_after_correction":((4,2),"conflict"),
}

@dataclass(frozen=True)
class Case:
    group: str
    variant: int
    kind: str
    question: str
    source: str
    labels: tuple
    expected: str


def cases(split):
    rng=random.Random({"train":440,"validation":441,"test":442}[split])
    pairs=list(itertools.product(NAMES[split],NAMES[split],("kode","merke")))
    pairs=[p for p in pairs if p[0]!=p[1]]
    rng.shuffle(pairs)
    for i,(p,other,field) in enumerate(pairs[:GROUPS[split]]):
        template=PATTERNS[split][i%len(PATTERNS[split])]
        for variant,(value,other_value) in enumerate((VALUES[split],VALUES[split][::-1])):
            for kind,(labels,expected) in SCENARIOS.items():
                sentences=[]
                for j,label in enumerate(labels):
                    if label:
                        text=template[label-1].format(p=p,f=field,v=value)
                    else:
                        # Same lexical cues may appear in unrelated statements;
                        # alternate which query key is absent.
                        distractor=(i+j+variant)%3
                        keys=[p,field,value]
                        keys[distractor]=(other if distractor==0 else
                            ("merke" if field=="kode" else "kode") if distractor==1 else other_value)
                        text=template[(i+j)%5].format(p=keys[0],f=keys[1],v=keys[2])
                    sentences.append(text)
                yield Case(f"{split}:{i}",variant,kind,f"Har {p} {field} {value}?",
                           " ".join(sentences),labels,expected)


@lru_cache(maxsize=8192)
def hashed(word):
    return features(word)


def encode(source,question):
    if not isinstance(question,str) or len(question)>256:
        raise ValueError("Question outside bounds")
    match=QUESTION.fullmatch(question.strip())
    if not match:
        raise ValueError("Explicit person, attribute and value question required")
    if not isinstance(source,str) or len(source)>4096:
        raise ValueError("Source outside bounds")
    keys=[w.casefold() for w in match.groups()]
    encoded=[]
    lexical=[]
    offsets=[]
    for sentence in re.finditer(r"[^.]+(?:\.|$)",source):
        words=WORD.findall(sentence.group())
        if not 1<=len(words)<=MAX_WORDS:
            raise ValueError("Statement outside bounds")
        flags=[[float(w.casefold()==k) for k in keys] for w in words]
        encoded.append([hashed(w) for w in words]+[[0]*MAX_FEATURES]*(MAX_WORDS-len(words)))
        lexical.append(flags+[[0.,0.,0.]]*(MAX_WORDS-len(words)))
        start=sentence.start()+len(sentence.group())-len(sentence.group().lstrip())
        offsets.append((start,sentence.end()))
    if len(encoded)>8:
        raise ValueError("Too many statements")
    return encoded,lexical,offsets


def tensorize(rows):
    xs,ls,ys=[],[],[]
    for row in rows:
        x,l,offsets=encode(row.source,row.question)
        if len(x)!=2 or len(x)!=len(row.labels):
            raise ValueError("Fixture sentence count")
        xs.append(x);ls.append(l);ys.append(row.labels)
    return torch.tensor(xs),torch.tensor(ls),torch.tensor(ys)


class Reader(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding=nn.Embedding(BUCKETS,48,padding_idx=0)
        self.project=nn.Linear(51,48)
        self.conv=nn.Conv1d(48,48,5,padding=2)
        self.output=nn.Sequential(nn.Linear(51,48),nn.GELU(),nn.Linear(48,len(LABELS)))

    def forward(self,x,lexical):
        b,s,w,_=x.shape
        mask=x.ne(0).any(dim=-1)
        words=F.normalize(self.embedding(x).sum(dim=-2),dim=-1,eps=1e-6)
        h=F.gelu(self.project(torch.cat((words,lexical),dim=-1)))
        m=mask.reshape(b*s,1,w)
        h=h.reshape(b*s,w,48).transpose(1,2)*m
        h=(h+F.gelu(self.conv(h)))*m
        pooled=h.masked_fill(~m,-1e4).max(dim=-1).values.reshape(b,s,48)
        return self.output(torch.cat((pooled,lexical.max(dim=2).values),dim=-1))


def aggregate(source,offsets,labels):
    """Only explicit correction labels supersede previous relevant assertions.
    Uncertainty adds no asserted polarity. Missing evidence is not denial.
    """
    if len(offsets)!=len(labels):
        raise ValueError("Statement count mismatch")
    active=[]
    trace=[]
    previous_end=0
    for span,label in zip(offsets,labels):
        start,end=span
        if (type(label) is not int or not 0<=label<len(LABELS) or
                not previous_end<=start<end<=len(source)):
            raise ValueError("Invalid stance or offset")
        previous_end=end
        trace.append({"span":span,"quote":source[start:end],"stance":LABELS[label]})
        if label in (4,5):
            active=[]
        if label in (1,2,4,5):
            active.append((len(trace)-1,label in (1,4)))
    signs={positive for _,positive in active}
    status="unknown" if not signs else "conflict" if len(signs)==2 else "supported" if True in signs else "refuted"
    return {"status":status,"evidence":trace,"active_indices":[i for i,_ in active],
            "truth_verified":False}


def loss(model,x,l,y):
    return F.cross_entropy(model(x,l).flatten(0,1),y.flatten())


@torch.no_grad()
def evaluate(model,rows,data):
    model.eval()
    x,l,y=data
    predicted=[]
    for start in range(0,len(rows),64):
        predicted.extend(model(x[start:start+64],l[start:start+64]).argmax(dim=-1).tolist())
    kinds=defaultdict(list)
    statement_correct=0
    for row,labels in zip(rows,predicted):
        _,_,spans=encode(row.source,row.question)
        result=aggregate(row.source,spans,labels)
        kinds[row.kind].append(result["status"]==row.expected)
        statement_correct+=sum(a==b for a,b in zip(labels,row.labels))
    return {"questions":len(rows),"correct":sum(sum(v) for v in kinds.values()),
            "statement_correct":statement_correct,"statement_total":len(rows)*2,
            "kinds":{k:{"correct":sum(v),"questions":len(v)} for k,v in sorted(kinds.items())},
            "no_source_status_by_rule":aggregate("",[],[])["status"]}


def train(seed):
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    model=Reader()
    tr=list(cases("train"));va=list(cases("validation"))
    td=tensorize(tr);vd=tensorize(va)
    opt=torch.optim.AdamW(model.parameters(),lr=.002)
    rng=torch.Generator().manual_seed(seed)
    best=None;state=None
    for step in range(1,601):
        model.train()
        ix=torch.randint(len(tr),(48,),generator=rng)
        opt.zero_grad(set_to_none=True)
        value=loss(model,*(v[ix] for v in td))
        if not torch.isfinite(value):
            raise ValueError("Nonfinite loss")
        value.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        if step%50==0:
            model.eval()
            with torch.no_grad():
                vl=float(loss(model,*vd))
            if best is None or vl<best["validation_loss"]:
                best={"step":step,"validation_loss":vl}
                state={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(state)
    test=list(cases("test"))
    return {"format":"aha-statement-stance-v1","mode":"synthetic","seed":seed,
            "parameters":sum(p.numel() for p in model.parameters()),"steps":600,
            "training_questions":len(tr),"best":best,
            "validation":evaluate(model,va,vd),"test":evaluate(model,test,tensorize(test)),
            "production_ready":False,
            "warning":"Restricted question parser and fictional templates. Explicit correction aggregation is rule-based; no general truth verification."}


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
