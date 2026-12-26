"""FM 9.4: structured promise classification and validation-only abstention calibration."""
import argparse
import hashlib
import json
import math
import random
from collections import Counter
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F

LABELS=("fulfilled","broken","active","expired")
COUNTS={"train":288,"validation":72,"test":72}
FIELDS=("targetMinutes","targetMatches","observedMinutes","observedMatches","openedSeason","asOfSeason")
ARMS=("raw","relations")

def require(ok,message):
    if not ok:raise ValueError(message)

def facts_vector(facts,arm):
    require(type(facts) is dict and set(facts)==set(FIELDS),"Invalid fields")
    require(all(type(v) is int for v in facts.values()),"Noninteger promise measurement")
    target,limit,minutes,matches,opened,asof=(facts[k] for k in FIELDS)
    require(target==30 and limit==3 and 0<=minutes<=120+target and 0<=matches<=limit and 1<=opened<=asof<=100,"Invalid promise range")
    require(matches!=0 or minutes==0,"Minutes without available match")
    vector=[target/120,limit/3,minutes/120,matches/3,opened/100,asof/100]
    if arm=="relations":
        # Generic threshold differences, not the status label.
        vector += [(minutes-target)/120,(matches-limit)/3,(asof-opened)/100,
                   float(minutes>=target),float(matches>=limit),float(asof>opened)]
    return vector

def exact_status(f):
    # Independent reference for this specific existing engine contract.
    if f["observedMinutes"]>=f["targetMinutes"]:return "fulfilled"
    if f["observedMatches"]>=f["targetMatches"]:return "broken"
    if f["asOfSeason"]>f["openedSeason"]:return "expired"
    return "active"

def reconstruct(observations):
    require(type(observations) is list and len(observations)<=6,"Invalid observations")
    minutes=matches=0
    for row in observations:
        require(type(row) is dict and set(row)=={"available","minutes"} and type(row["available"]) is bool and type(row["minutes"]) is int and 0<=row["minutes"]<=120,"Invalid observation")
        require(row["available"] or row["minutes"]==0,"Unavailable match with minutes")
        if not row["available"] or matches>=3 or minutes>=30:continue
        matches+=1;minutes+=row["minutes"]
    return minutes,matches

def flatten(pairs):
    return [t for p in pairs for t in p["tasks"]]

def load(path,commit):
    raw=Path(path).read_bytes();require(len(raw)<4_000_000,"Oversize corpus")
    c=json.loads(raw)
    require(c.get("format")=="fm-aha-promise-curriculum.v1" and c.get("mode")=="synthetic-only" and c.get("sourceCommit")==commit,"Invalid provenance")
    require(c["labels"]==list(LABELS) and set(c["splits"])==set(COUNTS),"Invalid labels or splits")
    require(c["counts"]=={s:{"pairs":n,"tasks":2*n} for s,n in COUNTS.items()},"Wrong counts")
    seen=set();families=set();pair_ids=set();checks=0
    for split,n in COUNTS.items():
        ps=c["splits"][split]
        local={p["family"] for p in ps}
        require(len(ps)==n and len(local)==n//6 and not local&families,"Family leakage")
        families|=local
        combos=Counter()
        for p in ps:
            require(p["id"] not in pair_ids and len(p["tasks"])==2,"Bad pair")
            pair_ids.add(p["id"])
            a,b=p["tasks"]
            require(a["label"]!=b["label"] and a["facts"]!=b["facts"],"Missing contrast")
            combos[tuple(sorted([a["label"],b["label"]]))]+=1
            for t in (a,b):
                require(t["id"].startswith(split+":") and t["id"] not in seen and t["family"]==p["family"] and t["label"] in LABELS,"Invalid identity")
                seen.add(t["id"])
                f=t["facts"];facts_vector(f,"raw");facts_vector(f,"relations");checks+=2
                require(reconstruct(t["observations"])==(f["observedMinutes"],f["observedMatches"]),"Engine observation aggregate mismatch");checks+=1
                require(exact_status(f)==t["label"],"Engine/reference mismatch");checks+=1
        require(len(combos)==6 and set(combos.values())=={n//6},"Unbalanced status contrast pairs")
    return c,hashlib.sha256(raw).hexdigest(),checks

class PromiseClassifier(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.layers=nn.Sequential(nn.Linear(width,48),nn.GELU(),nn.Linear(48,32),nn.GELU(),nn.Linear(32,len(LABELS)))
    def forward(self,x):return self.layers(x)

def batch(rows,arm):
    return torch.tensor([facts_vector(t["facts"],arm) for t in rows],dtype=torch.float32),torch.tensor([LABELS.index(t["label"]) for t in rows],dtype=torch.long)

@torch.no_grad()
def predictions(model,pairs,arm):
    model.eval();rows=flatten(pairs);x,y=batch(rows,arm);z=model(x)
    require(bool(torch.isfinite(z).all()),"Nonfinite scores")
    confidence,answers=z.softmax(1).max(1)
    return [{"id":t["id"],"label":t["label"],"prediction":LABELS[int(a)],"confidence":float(p),
             "correct":int(a)==int(b)} for t,a,b,p in zip(rows,answers,y,confidence)],float(F.cross_entropy(z,y))

def metrics(rows,pairs,threshold=0.0):
    kept=[r for r in rows if r["confidence"]>=threshold]
    by_id={r["id"]:r for r in kept}
    complete=0;both=0
    for p in pairs:
        a,b=(by_id.get(t["id"]) for t in p["tasks"])
        if a and b:
            complete+=1;both+=int(a["correct"] and b["correct"])
    return {"tasks":len(rows),"answered":len(kept),"correct":sum(r["correct"] for r in kept),
            "errors":sum(not r["correct"] for r in kept),"coverage":len(kept)/len(rows),
            "selective_accuracy":sum(r["correct"] for r in kept)/len(kept) if kept else None,
            "pairs":len(pairs),"complete_pairs":complete,"both_correct_pairs":both,
            "by_status":{k:{"tasks":sum(r["label"]==k for r in rows),"answered":sum(r["label"]==k for r in kept),
                           "correct":sum(r["label"]==k and r["correct"] for r in kept)} for k in LABELS}}

def calibrate(rows,pairs):
    # Fixed policy: max validation coverage with zero observed validation errors,
    # at least 24 answers; otherwise abstain on everything. No test data.
    best=None
    for threshold in sorted({0.0,*(r["confidence"] for r in rows)}):
        m=metrics(rows,pairs,threshold)
        if m["answered"]>=24 and m["errors"]==0:
            if best is None or m["answered"]>best[1]["answered"]:best=(threshold,m)
    return best if best is not None else (1.1,metrics(rows,pairs,1.1))

def fit(tr,va,arm,seed,steps):
    torch.manual_seed(seed);rng=random.Random(seed)
    model=PromiseClassifier(len(facts_vector(tr[0]["tasks"][0]["facts"],arm)))
    opt=torch.optim.AdamW(model.parameters(),lr=0.003)
    schedule=[];best=None;best_state=None;history=[]
    def record(step):
        nonlocal best,best_state
        rows,loss=predictions(model,va,arm);m=metrics(rows,va)
        history.append({"step":step,"loss":loss,"metrics":m})
        key=(-m["both_correct_pairs"],loss)
        if best is None or key<best[0]:
            best=(key,step);best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
    record(0)
    for step in range(1,steps+1):
        while len(schedule)<16:
            order=list(range(len(tr)));rng.shuffle(order);schedule+=order
        rows=flatten([tr[i] for i in schedule[:16]]);schedule=schedule[16:]
        x,y=batch(rows,arm);model.train();opt.zero_grad(set_to_none=True)
        loss=F.cross_entropy(model(x),y);require(bool(torch.isfinite(loss)),"Nonfinite training loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);opt.step()
        if step%20==0 or step==steps:record(step)
    model.load_state_dict(best_state)
    return model,best[1],history

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,required=True);p.add_argument("--source-commit",required=True)
    p.add_argument("--arm",choices=ARMS,required=True);p.add_argument("--seed",type=int,required=True)
    p.add_argument("--steps",type=int,default=240);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();require(1<=a.steps<=1000,"Invalid steps");torch.set_num_threads(2)
    c,digest,checks=load(a.corpus,a.source_commit)
    tr,va,te=(c["splits"][s] for s in ("train","validation","test"))
    model,selected,history=fit(tr,va,a.arm,a.seed,a.steps)
    val,_=predictions(model,va,a.arm);threshold,calibration=calibrate(val,va)
    test,_=predictions(model,te,a.arm)
    prior=Counter(t["label"] for t in flatten(tr))
    fixed=max(LABELS,key=lambda k:prior[k])
    baseline=[{"id":t["id"],"label":t["label"],"prediction":fixed,"correct":fixed==t["label"],"confidence":1.0} for t in flatten(te)]
    oracle=[{"id":t["id"],"label":t["label"],"prediction":exact_status(t["facts"]),"correct":exact_status(t["facts"])==t["label"],"confidence":1.0} for t in flatten(te)]
    known={tuple(t["facts"][k] for k in FIELDS) for t in flatten(tr)}
    novel=[r for r,t in zip(test,flatten(te)) if tuple(t["facts"][k] for k in FIELDS) not in known]
    require(metrics(baseline,te)["both_correct_pairs"]==0,"Source-free pair invariant")
    report={"format":"aha-fm-promise-calibration-9.4","mode":"synthetic-only","sourceCommit":a.source_commit,
        "corpus_sha256":digest,"counts":c["counts"],"seed":a.seed,"arm":a.arm,
        "gradient_updates":a.steps,"selected_step":selected,"preflight_checks":checks,"parameters":sum(p.numel() for p in model.parameters()),
        "threshold":threshold,"validation_calibration":calibration,
        "heldout":metrics(test,te),"heldout_calibrated":metrics(test,te,threshold),
        "constant_baseline":metrics(baseline,te),"exact_engine_reference":metrics(oracle,te),
        "novel_numeric_vectors":{"tasks":len(novel),"correct":sum(r["correct"] for r in novel)},
        "history":history,"heldout_rows":test,"independent_benchmark":False,
        "production_model":False,"language_understanding_claim":False,"engine_authoritative":True}
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    torch.save({"state_dict":model.state_dict(),"arm":a.arm,"threshold":threshold,"labels":LABELS,
                "mode":"synthetic-only","sourceCommit":a.source_commit},a.out/"fm-promise-classifier.pt")
    print("AHA_FM_PROMISE "+json.dumps({k:v for k,v in report.items() if k not in ("history","heldout_rows")},sort_keys=True))
if __name__=="__main__":main()
