"""Experimental learned word-span extraction from unannotated synthetic notes."""
import argparse
import itertools
import json
import math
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

WORD=re.compile(r"[^\W\d_]+",re.UNICODE)
QUESTIONS=(
    re.compile(r"Hva er (kode|merke) for ([^\W\d_]+)\?",re.IGNORECASE),
    re.compile(r"Hvilken (kode|merke) har ([^\W\d_]+)\?",re.IGNORECASE),
)
NAMES={
    "train":("Agnes","Bard","Dorte","Einar","Gro","Helge","Ingrid","Jens"),
    "validation":("Knut","Lise","Marta","Nora","Oskar","Pia","Rolf","Siri"),
    "test":("Tora","Ulf","Vera","Wilma","Ylva","Aksel","Beate","Cecilie"),
}
VALUES={"train":("korall","indigo"),"validation":("kobber","sølv"),"test":("lilla","mint")}
PATTERNS={
    "train":("{name} fikk {field} {value}.","{field} til {name} er {value}.",
             "{name} har {field} {value}.","{value} er {field} for {name}."),
    "validation":("{name} står med {field} {value}.",),
    "test":("{name} er registrert med {field} {value}.",
            "{value} ble oppført som {field} til {name}."),
}
GROUPS={"train":96,"validation":24,"test":24}
MAX_SENTENCES=3
MAX_WORDS=18
PAD_FEATURE=[0]*MAX_FEATURES

@dataclass(frozen=True)
class Example:
    group: str
    variant: int
    kind: str
    source: str
    question: str
    gold_spans: tuple
    answer: str


def examples(split):
    rng=random.Random({"train":240,"validation":241,"test":242}[split])
    triples=list(itertools.permutations(NAMES[split],3))
    rng.shuffle(triples)
    for i,(a,b,c) in enumerate(triples[:GROUPS[split]]):
        field,other=("kode","merke") if i%2==0 else ("merke","kode")
        patterns=PATTERNS[split]
        pattern=patterns[i%len(patterns)]
        for variant,values in enumerate((VALUES[split],VALUES[split][::-1])):
            def sentence(name,value):
                return pattern.format(name=name,field=field,value=value)
            for kind,entity,asked,positions in (
                ("first",a,field,(0,)),("second",b,field,(1,)),
                ("absent_person",c,field,()),("absent_field",a,other,()),
                ("conflict",a,field,(0,1)),
            ):
                text=sentence(a,values[0])+" "+sentence(a if kind=="conflict" else b,values[1])
                # Gold offsets are supervision/evaluation only; encode() never receives them.
                offsets=tuple((m.start(),m.end()) for m in WORD.finditer(text)
                              if m.group() in [values[j] for j in positions])
                if len(offsets)!=len(positions):
                    raise ValueError("Unexpected fixture offsets")
                q=(f"Hva er {asked} for {entity}?" if i%2==0 else f"Hvilken {asked} har {entity}?")
                yield Example(f"{split}:{i}",variant,kind,text,q,offsets,
                              values[positions[0]] if len(positions)==1 else "ukjent")


@lru_cache(maxsize=4096)
def word_features(word):
    return features(word)


def parse_question(question):
    if not isinstance(question,str) or len(question)>256:
        raise ValueError("Unsupported question")
    for pattern in QUESTIONS:
        m=pattern.fullmatch(question.strip())
        if m:
            return m[2],m[1]
    raise ValueError("Only explicit person and attribute questions supported")


def encode(source,question):
    """All words in plain source text are possible answer spans."""
    entity,field=parse_question(question)
    if not isinstance(source,str) or len(source)>2048:
        raise ValueError("Source outside experiment bounds")
    q=[word_features(entity),word_features(field)]
    if not source.strip():
        return q,[],[]
    sentences=list(re.finditer(r"[^.]+(?:\.|$)",source))
    if not 1<=len(sentences)<=MAX_SENTENCES:
        raise ValueError("Too many sentences")
    x=[]
    spans=[]
    for sentence in sentences:
        tokens=list(WORD.finditer(sentence.group()))
        if not 1<=len(tokens)<=MAX_WORDS:
            raise ValueError("Sentence outside experiment bounds")
        x.append([word_features(m.group()) for m in tokens]+[PAD_FEATURE]*(MAX_WORDS-len(tokens)))
        offsets=[(sentence.start()+m.start(),sentence.start()+m.end()) for m in tokens]
        spans.append(offsets+[None]*(MAX_WORDS-len(offsets)))
    x.extend([[PAD_FEATURE]*MAX_WORDS]*(MAX_SENTENCES-len(x)))
    spans.extend([[None]*MAX_WORDS]*(MAX_SENTENCES-len(spans)))
    return q,x,spans


def pack(example):
    q,x,spans=encode(example.source,example.question)
    gold=set(example.gold_spans)
    if not gold.issubset({s for sentence in spans for s in sentence if s is not None}):
        raise ValueError("Gold is not a word span")
    y=[[float(span in gold) for span in sentence] for sentence in spans]
    return q,x,y


def tensorize(rows):
    q,x,y=zip(*(pack(r) for r in rows))
    return torch.tensor(q),torch.tensor(x),torch.tensor(y,dtype=torch.float32)


class SpanReader(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding=nn.Embedding(BUCKETS,48,padding_idx=0)
        self.project=nn.Linear(52,48)
        self.context1=nn.Conv1d(48,48,5,padding=2)
        self.context2=nn.Conv1d(48,48,5,padding=2)
        self.output=nn.Linear(48,1)

    def encode_words(self,x):
        return F.normalize(self.embedding(x).sum(dim=-2),dim=-1,eps=1e-6)

    def forward(self,q,x):
        b,c,w,_=x.shape
        mask=x.ne(0).any(dim=-1)
        query=self.encode_words(q)
        words=self.encode_words(x)
        sim=torch.einsum("bqd,bcwd->bcwq",query,words)
        best=sim.masked_fill(~mask.unsqueeze(-1),-1.).max(dim=2,keepdim=True).values.expand_as(sim)
        h=F.gelu(self.project(torch.cat((words,sim,best),dim=-1)))
        # Padded words cannot influence the next convolution.
        m=mask.reshape(b*c,1,w)
        h=h.reshape(b*c,w,48).transpose(1,2)*m
        h=(h+F.gelu(self.context1(h)))*m
        h=(h+F.gelu(self.context2(h)))*m
        return self.output(h.transpose(1,2)).reshape(b,c,w)


def select(source,spans,probabilities):
    if len(spans)!=len(probabilities):
        raise ValueError("Sentence count mismatch")
    selected=[]
    for sentence,scores in zip(spans,probabilities):
        if len(sentence)!=len(scores):
            raise ValueError("Word count mismatch")
        for span,p in zip(sentence,scores):
            if not math.isfinite(p) or not 0<=p<=1:
                raise ValueError("Invalid probability")
            if span is not None and p>=0.5:
                start,end=span
                if not 0<=start<end<=len(source):
                    raise ValueError("Invalid source span")
                selected.append(span)
    if len(selected)!=1:
        return {"answer":"ukjent","span":None}
    start,end=selected[0]
    return {"answer":source[start:end],"span":selected[0]}


def loss_for(model,q,x,y):
    mask=x.ne(0).any(dim=-1)
    logits=model(q,x)[mask]
    return F.binary_cross_entropy_with_logits(logits,y[mask],pos_weight=logits.new_tensor(6.0))


@torch.no_grad()
def measure(model,rows,data):
    model.eval()
    q,x,y=data
    probs=[]
    for i in range(0,len(rows),32):
        probs.extend(model(q[i:i+32],x[i:i+32]).sigmoid().tolist())
    hits=defaultdict(list)
    pairs=defaultdict(list)
    answerability=0
    grounded=0
    for row,p in zip(rows,probs):
        _,_,spans=encode(row.source,row.question)
        result=select(row.source,spans,p)
        hit=result["answer"]==row.answer and (result["span"] in row.gold_spans if row.answer!="ukjent" else result["span"] is None)
        hits[row.kind].append(hit)
        answerability+=(result["answer"]!="ukjent")== (row.answer!="ukjent")
        if result["span"] is not None:
            start,end=result["span"]
            grounded+=result["answer"]==row.source[start:end]
        if row.kind in ("first","second"):
            pairs[row.group,row.kind].append(hit)
    return {"questions":len(rows),"correct":sum(sum(v) for v in hits.values()),
            "answerability_correct":answerability,
            "returned_exact_source_spans":grounded,
            "complete_contrast_pairs":sum(len(v)==2 and all(v) for v in pairs.values()),
            "contrast_pairs":len(pairs),
            "kinds":{k:{"questions":len(v),"correct":sum(v)} for k,v in sorted(hits.items())},
            "no_source_correct_by_rule":len(rows) if select("",[],[])["answer"]=="ukjent" else 0}


def train(seed):
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    model=SpanReader()
    tr=list(examples("train"))
    va=list(examples("validation"))
    training=tensorize(tr)
    validation=tensorize(va)
    opt=torch.optim.AdamW(model.parameters(),lr=.003)
    rng=torch.Generator().manual_seed(seed)
    best=None
    state=None
    for step in range(1,701):
        model.train()
        ix=torch.randint(len(tr),(32,),generator=rng)
        q,x,y=(v[ix] for v in training)
        opt.zero_grad(set_to_none=True)
        loss=loss_for(model,q,x,y)
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        if step%50==0:
            model.eval()
            with torch.no_grad():
                v=float(loss_for(model,*validation))
            if best is None or v<best["validation_loss"]:
                best={"step":step,"validation_loss":v}
                state={k:t.detach().clone() for k,t in model.state_dict().items()}
    model.load_state_dict(state)
    val=measure(model,va,validation)
    test=list(examples("test"))
    return {"format":"aha-unmarked-span-reader-v1","mode":"synthetic","seed":seed,
            "parameters":sum(p.numel() for p in model.parameters()),
            "training_questions":len(tr),"steps":700,"best":best,
            "validation":val,"test":measure(model,test,tensorize(test)),
            "production_ready":False,
            "warning":"All source words are candidates; question parser is rule-based. Fresh fictional templates only, not general reading comprehension."}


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
