"""Synthetic contiguous span extraction with per-sentence null decisions."""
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

WORD=re.compile(r"[^\W\d_]+",re.UNICODE)
QUESTION=re.compile(r"Hva er (kode|merke) for ([^\W\d_]+)\?",re.IGNORECASE)
NAMES={
    "train":("Alma","Bodil","Egil","Finn","Gerd","Håkon","Iris","Joakim"),
    "validation":("Kristin","Linn","Martin","Nina","Odd","Paul","Rita","Stian"),
    "test":("Signe","Trond","Vilde","Åsmund","Elise","Hugo","Nanna","Rune"),
}
VALUES={
    "train":(("gran","bjørk"),("blå stein","gul fjær"),("liten rød sirkel","stor grønn trekant")),
    "validation":(("perle","opal"),("hvit skjell","brun pinne"),("mørk blå stjerne","lys gul firkant")),
    "test":(("mose","lyng"),("lilla stripe","grå prikk"),("bred svart bue","smal hvit ring")),
}
PATTERNS={
    "train":("{name} har {field} {value}.","{value} er {field} for {name}.",
             "{field} for {name} er {value}.","I listen har {name} {field} {value}."),
    "validation":("{name} står med {field} {value}.","{field} til {name} er {value}."),
    "test":("I oversikten står {name} med {field} {value}.",
            "{value} ble valgt som {field} for {name}."),
}
GROUPS={"train":96,"validation":24,"test":24}
SENTENCES=3
WORDS=18
MAX_LENGTH=3
# Index 0 is null; the remaining indices are every possible word interval.
INTERVALS=[(i,i+n) for i in range(WORDS) for n in range(1,MAX_LENGTH+1) if i+n<=WORDS]
STARTS=[i for i,j in INTERVALS]
ENDS=[j-1 for i,j in INTERVALS]
LENGTHS=[j-i-1 for i,j in INTERVALS]

@dataclass(frozen=True)
class Example:
    group: str
    variant: int
    kind: str
    source: str
    question: str
    gold: tuple
    answer: str


def examples(split):
    rng=random.Random({"train":340,"validation":341,"test":342}[split])
    groups=list(itertools.permutations(NAMES[split],4))
    rng.shuffle(groups)
    for i,(a,b,c,d) in enumerate(groups[:GROUPS[split]]):
        field,other=("kode","merke") if i%2==0 else ("merke","kode")
        pattern=PATTERNS[split][(i//3)%len(PATTERNS[split])]
        pair=VALUES[split][i%3]
        for variant,values in enumerate((pair,pair[::-1])):
            for kind,person,asked,indices in (
                ("first",a,field,(0,)),("second",b,field,(1,)),
                ("absent_person",c,field,()),("absent_field",a,other,()),
                ("conflict",a,field,(0,1)),
            ):
                sentences=[pattern.format(name=a,field=field,value=values[0]),
                           pattern.format(name=a if kind=="conflict" else b,field=field,value=values[1]),
                           pattern.format(name=d,field=other,value="anker")]
                # Distractor is placed before, between or after the two relevant sentences.
                order=[0,1]
                order.insert(i%3,2)
                source=" ".join(sentences[j] for j in order)
                gold=[]
                offset=0
                for j in order:
                    sentence=sentences[j]
                    if j in indices:
                        start=sentence.index(values[j])
                        gold.append((offset+start,offset+start+len(values[j])))
                    offset+=len(sentence)+1
                yield Example(f"{split}:{i}",variant,kind,source,
                              f"Hva er {asked} for {person}?",tuple(gold),
                              values[indices[0]] if len(indices)==1 else "ukjent")


@lru_cache(maxsize=8192)
def hashed(word):
    return features(word)


def encode(source,question):
    if not isinstance(question,str) or len(question)>256:
        raise ValueError("Unsupported question")
    match=QUESTION.fullmatch(question.strip())
    if not match:
        raise ValueError("Explicit person and attribute question required")
    if not isinstance(source,str) or len(source)>4096:
        raise ValueError("Source outside experiment bounds")
    field,person=(v.casefold() for v in match.groups())
    if not source.strip():
        return [],[],[]
    sentences=list(re.finditer(r"[^.]+(?:\.|$)",source))
    if not 1<=len(sentences)<=SENTENCES:
        raise ValueError("Too many sentences")
    encoded=[]
    lexical=[]
    spans=[]
    for sentence in sentences:
        tokens=list(WORD.finditer(sentence.group()))
        if not 1<=len(tokens)<=WORDS:
            raise ValueError("Too many words")
        words=[m.group() for m in tokens]
        encoded.append([hashed(w) for w in words]+[[0]*MAX_FEATURES]*(WORDS-len(words)))
        flags=[[float(w.casefold()==person),float(w.casefold()==field)] for w in words]
        lexical.append(flags+[[0.,0.]]*(WORDS-len(words)))
        spans.append([None]+[(sentence.start()+tokens[i].start(),sentence.start()+tokens[j-1].end())
                     if j<=len(tokens) else None for i,j in INTERVALS])
    while len(encoded)<SENTENCES:
        encoded.append([[0]*MAX_FEATURES]*WORDS)
        lexical.append([[0.,0.]]*WORDS)
        spans.append([None]*(len(INTERVALS)+1))
    return encoded,lexical,spans


def pack(row):
    x,l,spans=encode(row.source,row.question)
    y=[]
    matched=[]
    for sentence in spans:
        candidates=[i for i,s in enumerate(sentence) if s is not None and s in row.gold]
        if len(candidates)>1:
            raise ValueError("Multiple gold spans in one sentence")
        y.append(candidates[0] if candidates else 0)
        matched.extend(sentence[i] for i in candidates)
    if set(matched)!=set(row.gold):
        raise ValueError("Gold offsets are not candidates")
    return x,l,y


def tensorize(rows):
    x,l,y=zip(*(pack(r) for r in rows))
    return torch.tensor(x),torch.tensor(l),torch.tensor(y)


class Reader(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding=nn.Embedding(BUCKETS,48,padding_idx=0)
        self.project=nn.Linear(52,48)
        self.conv=nn.Conv1d(48,48,5,padding=2)
        self.span_score=nn.Sequential(nn.Linear(99,48),nn.GELU(),nn.Linear(48,1))
        self.null_score=nn.Sequential(nn.Linear(50,24),nn.GELU(),nn.Linear(24,1))
        self.register_buffer("starts",torch.tensor(STARTS))
        self.register_buffer("ends",torch.tensor(ENDS))
        self.register_buffer("lengths",F.one_hot(torch.tensor(LENGTHS),3).float())

    def forward(self,x,lexical):
        b,s,w,_=x.shape
        mask=x.ne(0).any(dim=-1)
        word=F.normalize(self.embedding(x).sum(dim=-2),dim=-1,eps=1e-6)
        summary=lexical.max(dim=2,keepdim=True).values
        h=F.gelu(self.project(torch.cat((word,lexical,summary.expand_as(lexical)),dim=-1)))
        m=mask.reshape(b*s,1,w)
        h=h.reshape(b*s,w,48).transpose(1,2)*m
        h=(h+F.gelu(self.conv(h)))*m
        h=h.transpose(1,2).reshape(b,s,w,48)
        start=h[:,:,self.starts,:]
        end=h[:,:,self.ends,:]
        length=self.lengths.view(1,1,-1,3).expand(b,s,-1,3)
        scores=self.span_score(torch.cat((start,end,length),dim=-1)).squeeze(-1)
        valid=mask[:,:,self.starts]&mask[:,:,self.ends]
        scores=scores.masked_fill(~valid,-1e4)
        pooled=h.masked_fill(~mask.unsqueeze(-1),-1e4).max(dim=2).values
        pooled=torch.where(mask.any(dim=2,keepdim=True),pooled,torch.zeros_like(pooled))
        null=self.null_score(torch.cat((pooled,summary.squeeze(2)),dim=-1))
        return torch.cat((null,scores),dim=-1)


def choose(source,spans,indices):
    if len(spans)!=len(indices):
        raise ValueError("Invalid sentence decisions")
    selected=[]
    for sentence,index in zip(spans,indices):
        if type(index) is not int or not 0<=index<len(sentence):
            raise ValueError("Invalid interval index")
        if index:
            span=sentence[index]
            if span is None or not 0<=span[0]<span[1]<=len(source):
                raise ValueError("Invalid interval")
            selected.append(span)
    if len(selected)!=1:
        return {"answer":"ukjent","span":None}
    start,end=selected[0]
    return {"answer":source[start:end],"span":selected[0]}


def loss(model,x,l,y):
    scores=model(x,l)
    mask=x.ne(0).any(dim=-1).any(dim=-1)
    return F.cross_entropy(scores[mask],y[mask])


@torch.no_grad()
def evaluate(model,rows,data):
    model.eval()
    x,l,y=data
    outputs=[]
    for i in range(0,len(rows),32):
        outputs.extend(model(x[i:i+32],l[i:i+32]).argmax(dim=-1).tolist())
    kinds=defaultdict(list)
    lengths=defaultdict(list)
    pairs=defaultdict(list)
    positions=0
    for row,indices in zip(rows,outputs):
        # The fixture always has three sentences; unused padding would be null.
        _,_,spans=encode(row.source,row.question)
        result=choose(row.source,spans,indices)
        hit=result["answer"]==row.answer and (
            result["span"] in row.gold if row.answer!="ukjent" else result["span"] is None)
        kinds[row.kind].append(hit)
        positions+=sum(p==g for p,g in zip(indices,pack(row)[2]))
        if row.answer!="ukjent":
            lengths[str(len(row.answer.split()))].append(hit)
            pairs[row.group,row.kind].append(hit)
    stats=lambda d:{k:{"correct":sum(v),"questions":len(v)} for k,v in sorted(d.items())}
    return {"questions":len(rows),"correct":sum(sum(v) for v in kinds.values()),
            "sentence_decisions_correct":positions,"sentence_decisions":len(rows)*SENTENCES,
            "kinds":stats(kinds),"answer_word_lengths":stats(lengths),
            "complete_contrast_pairs":sum(len(v)==2 and all(v) for v in pairs.values()),
            "contrast_pairs":len(pairs),
            "no_source_correct_by_rule":len(rows) if choose("",[],[])["answer"]=="ukjent" else 0}


def train(seed):
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    model=Reader()
    tr=list(examples("train"))
    va=list(examples("validation"))
    data=tensorize(tr)
    vd=tensorize(va)
    opt=torch.optim.AdamW(model.parameters(),lr=.002)
    rng=torch.Generator().manual_seed(seed)
    best=None
    state=None
    for step in range(1,601):
        model.train()
        ix=torch.randint(len(tr),(32,),generator=rng)
        opt.zero_grad(set_to_none=True)
        value=loss(model,*(v[ix] for v in data))
        if not torch.isfinite(value):
            raise ValueError("Nonfinite training loss")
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
    test=list(examples("test"))
    return {"format":"aha-multiword-span-v1","mode":"synthetic","seed":seed,
            "parameters":sum(p.numel() for p in model.parameters()),"steps":600,
            "training_questions":len(tr),"best":best,
            "validation":evaluate(model,va,vd),"test":evaluate(model,test,tensorize(test)),
            "production_ready":False,
            "warning":"Explicit lexical query matching and restricted synthetic templates; not general semantic understanding."}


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
