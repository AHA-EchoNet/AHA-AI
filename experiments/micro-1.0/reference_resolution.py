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

# The classes are explicit semantic/grammatical annotations of these
# fictional noun phrases, not inferred personal characteristics.
CLASSES=("han","hun","den","det","de")
LEXICON={
    "train":{
        "han":("gutten","mannen","far"),
        "hun":("jenta","kvinnen","mor"),
        "den":("bilen","vesken","stolen"),
        "det":("huset","bordet","kartet"),
        "de":("barna","bøkene","hundene"),
    },
    "validation":{
        "han":("broren","onkelen"),
        "hun":("søsteren","tanten"),
        "den":("koppen","flasken"),
        "det":("skapet","brevet"),
        "de":("elevene","sekkene"),
    },
    "test":{
        "han":("bestefaren","sønnen"),
        "hun":("bestemoren","datteren"),
        "den":("bollen","nøkkelen"),
        "det":("glasset","kruset"),
        "de":("gjestene","kattene"),
    },
}
CLASS_OF={noun:kind for vocab in LEXICON.values()
          for kind,nouns in vocab.items() for noun in nouns}
# Deliberately not a general-purpose text parser. Anchors are parsed from
# explicit inventory sentences; unsupported constructions abstain.
FORMS={
    "train":("Først nevnes {a}. Deretter nevnes {b}.",
             "I listen står {a} først. I listen står {b} sist."),
    "validation":("Notisen nevner {a}. Den nevner også {b}.",),
    "test":("Første oppføring er {a}. Andre oppføring er {b}.",
            "Oversikten begynner med {a}. Oversikten avsluttes med {b}."),
}
REFERENCES=CLASSES+("den første","den andre")
QUESTION=re.compile(r"Hva viser «(han|hun|den|det|de|den første|den andre)» til i denne fiktive listen\?",re.IGNORECASE)
GROUPS={"train":120,"validation":40,"test":40}
KINDS=("unique_first","unique_second","ambiguous","missing","ordinal_first","ordinal_second")

@dataclass(frozen=True)
class Case:
    group: str
    kind: str
    source: str
    question: str
    gold: int  # 0 = unresolved, 1 = first, 2 = second


def cases(split):
    rng=random.Random({"train":540,"validation":541,"test":542}[split])
    vocab=LEXICON[split]
    for i in range(GROUPS[split]):
        c=CLASSES[i%len(CLASSES)]
        other=rng.choice([k for k in CLASSES if k!=c])
        a,b=rng.sample(vocab[c],2)
        d=rng.choice(vocab[other])
        form=FORMS[split][i%len(FORMS[split])]
        # Counterfactual swaps keep the reference unchanged while moving
        # its antecedent. Same-class ambiguity never defaults to recency.
        for kind,first,second,ref,gold in (
            ("unique_first",a,d,c,1),
            ("unique_second",d,a,c,2),
            ("ambiguous",a,b,c,0),
            ("missing",a,b,other,0),
            ("ordinal_first",a,d,"den første",1),
            ("ordinal_second",a,d,"den andre",2),
        ):
            yield Case(f"{split}:{i}",kind,form.format(a=first,b=second),
                       f"Hva viser «{ref}» til i denne fiktive listen?",gold)


def parse(source,question):
    if not isinstance(source,str) or not isinstance(question,str) or len(source)>512 or len(question)>256:
        raise ValueError("Input outside bounded reference fixture")
    q=QUESTION.fullmatch(question.strip())
    if not q:
        raise ValueError("Unsupported reference question")
    for forms in FORMS.values():
        for form in forms:
            pattern=re.escape(form).replace(re.escape("{a}"),r"(?P<a>[^\W\d_]+)").replace(re.escape("{b}"),r"(?P<b>[^\W\d_]+)")
            m=re.fullmatch(pattern,source,re.IGNORECASE)
            if m:
                spans=(m.span("a"),m.span("b"))
                nouns=tuple(source[start:end] for start,end in spans)
                if nouns[0].casefold()==nouns[1].casefold():
                    raise ValueError("Repeated noun is outside the fixture")
                return nouns,spans,q[1].casefold()
    raise ValueError("Unsupported source construction")


def result(source,spans,index):
    if type(index) is not int or index not in (0,1,2) or len(spans)!=2:
        raise ValueError("Invalid candidate selection")
    if index==0:
        return {"status":"unresolved","answer":None,"span":None,"truth_verified":False}
    start,end=spans[index-1]
    if not 0<=start<end<=len(source):
        raise ValueError("Invalid source span")
    return {"status":"reference_candidate","answer":source[start:end],"span":(start,end),
            "truth_verified":False}


def grammar_baseline(source,question):
    """Controlled-list convention only; not general Norwegian coreference."""
    try:
        nouns,spans,ref=parse(source,question)
    except ValueError:
        return {"status":"unsupported","answer":None,"span":None,"truth_verified":False}
    classes=[CLASS_OF.get(noun.casefold()) for noun in nouns]
    if None in classes:
        return result(source,spans,0)
    if ref in ("den første","den andre"):
        index=1 if ref=="den første" else 2
    else:
        matches=[i+1 for i,c in enumerate(classes) if c==ref]
        index=matches[0] if len(matches)==1 else 0
    return result(source,spans,index)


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
