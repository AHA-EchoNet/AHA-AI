"""FM 9.3: compare text-only, typed evidence, and hybrid neural ranking."""
import argparse
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from train import Micro
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"knowledge"))
from aha_tokenizer import learn,PAD
from academy_content_ranker import prompt,encode
from fm_ranker_pilot import pair_metrics
from fm_reasoning_pilot import require

COUNTS={"train":288,"validation":72,"test":72}
KINDS=("return_limit","load","promise","followup")
SOURCES={"return_limit":"src/football-manager-decisions.js","load":"src/football-manager-decisions.js",
         "promise":"src/football-player-promises.js","followup":"src/football-manager-review.js"}
FIELDS={
    "loadBefore":100,"loadAfter":100,"returnWeeks":4,"intensity":2,"recommendedMinutes":120,
    "matchMinutes":120,"promiseTargetMinutes":120,"promiseTargetMatches":3,
    "observedMinutes":120,"observedMatches":3,"linkedFollowups":1,"registeredPlans":1}
SCHEMAS={
    "return_limit":{"loadBefore","returnWeeks","intensity","recommendedMinutes"},
    "load":{"loadBefore","matchMinutes","intensity","loadAfter"},
    "promise":{"promiseTargetMinutes","promiseTargetMatches","observedMinutes","observedMatches"},
    "followup":{"linkedFollowups","registeredPlans"}}
STATUS=("Oppfylt","Brutt","Åpent","Oppfølging dokumentert","Ingen dokumentert oppfølging","Generell ferdighetsøkning bevist")
ARMS={"text_only":(True,False),"typed_facts":(False,True),"hybrid":(True,True)}
FEATURES=len(KINDS)+len(STATUS)+2+5*len(FIELDS)

def flatten(ps):
    return [t for p in ps for t in p["tasks"]]

def numeric(option):
    m=re.fullmatch(r"([0-9]+(?:[.,][0-9]+)?)(?: minutter)?",option)
    if not m:return None
    n=float(m[1].replace(",","."))
    require(math.isfinite(n) and 0<=n<=120,"Invalid numeric candidate")
    return n

def validate_facts(t):
    facts=t["facts"]
    require(type(facts) is dict and set(facts)==SCHEMAS[t["kind"]],"Unexpected fact fields")
    for k,v in facts.items():
        require(type(v) in (int,float) and math.isfinite(v) and 0<=v<=FIELDS[k],"Invalid fact value")
    if "intensity" in facts:require(0.6<=facts["intensity"]<=1.6,"Invalid intensity")
    if t["kind"] in ("return_limit","load"):
        require(all(numeric(o) is not None for o in t["options"]),"Expected numeric candidates")
    else:
        allowed=STATUS[:3] if t["kind"]=="promise" else STATUS[3:]
        require(set(t["options"])==set(allowed),"Invalid status options")

def read_curriculum(path,commit):
    raw=Path(path).read_bytes()
    require(len(raw)<5_000_000,"Oversized curriculum")
    c=json.loads(raw)
    require(c.get("format")=="fm-aha-structured-curriculum.v1" and c.get("mode")=="synthetic-only" and c.get("sourceCommit")==commit,"Wrong source")
    require(set(c["sources"])==set(SOURCES.values()) and set(c["splits"])==set(COUNTS),"Wrong schema")
    require(c["counts"]=={s:{"pairs":n,"tasks":2*n} for s,n in COUNTS.items()},"Wrong count")
    families=set();ids=set();pair_ids=set();passages=set()
    for split,n in COUNTS.items():
        ps=c["splits"][split]
        local={p["family"] for p in ps}
        require(len(ps)==n and len(local)==n//12 and not local&families,"Family leakage or count error")
        families|=local
        require(Counter(p["kind"] for p in ps)=={k:n//4 for k in KINDS},"Kind inventory mismatch")
        for p in ps:
            require(p["id"] not in pair_ids and len(p["tasks"])==2,"Duplicate or incomplete pair")
            pair_ids.add(p["id"]);a,b=p["tasks"]
            require(a["question"]==b["question"] and a["options"]==b["options"] and a["correct"]!=b["correct"],"Noncontrast pair")
            require(a["facts"]!=b["facts"],"Unchanged facts")
            for t in (a,b):
                require(t["id"].startswith(split+":") and t["id"] not in ids and t["text"] not in passages,"Duplicate example")
                require(t["family"]==p["family"] and t["kind"]==p["kind"] and t["source"]==SOURCES[t["kind"]],"Invalid source")
                require(t["text"].startswith("Øvingsspiller ") and t["overlap_checks"]==[t["text"]],"Unexpected nonfictional text")
                require(len(t["options"])==3 and len(set(t["options"]))==3 and type(t["correct"]) is int and 0<=t["correct"]<3,"Invalid options")
                validate_facts(t);ids.add(t["id"]);passages.add(t["text"])
    return c,hashlib.sha256(raw).hexdigest()

def structured(t,option,*,enabled,omit=False):
    # Only known fields, query type, and candidate text. Never reads "correct".
    if not enabled:return [0.0]*FEATURES
    num=numeric(option)
    vector=[float(t["kind"]==k) for k in KINDS]+[float(option==s) for s in STATUS]
    vector += [float(num is not None),0.0 if num is None else num/120]
    facts={} if omit else t["facts"]
    comparable={"loadBefore","loadAfter"} if t["kind"]=="load" else {"recommendedMinutes","matchMinutes","observedMinutes","promiseTargetMinutes"} if t["kind"]=="return_limit" else set()
    for key,scale in FIELDS.items():
        present=key in facts
        value=facts.get(key,0)
        compare=present and num is not None and key in comparable
        diff=(num-value)/scale if compare else 0.0
        vector += [float(present),value/scale,diff,abs(diff),float(compare and abs(num-value)<1e-7)]
    require(len(vector)==FEATURES and all(math.isfinite(x) for x in vector),"Feature schema mismatch")
    return vector

def prepare(t,tok,arm,*,omit=False):
    use_text,use_facts=ARMS[arm]
    rows,label=encode(t,tok,ablate=omit or not use_text)
    feats=[structured(t,o,enabled=use_facts,omit=omit) for o in t["options"]]
    return rows,feats,label

def preflight(c,tok):
    checks=0
    for ps in c["splits"].values():
        for p in ps:
            a,b=p["tasks"]
            for arm in ARMS:
                ea,eb=prepare(a,tok,arm),prepare(b,tok,arm)
                require((ea[0],ea[1])!=(eb[0],eb[1]),"Evidence contrast lost");checks+=1
                aa,bb=prepare(a,tok,arm,omit=True),prepare(b,tok,arm,omit=True)
                require((aa[0],aa[1])==(bb[0],bb[1]),"Source-free input differs");checks+=1
                # Correct labels cannot affect encoded candidate features.
                alternate={**a,"correct":(a["correct"]+1)%3}
                z=prepare(alternate,tok,arm)
                require((ea[0],ea[1])==(z[0],z[1]),"Label leaked into input");checks+=1
                permuted={**a,"options":list(reversed(a["options"])),"correct":2-a["correct"]}
                z=prepare(permuted,tok,arm)
                require(ea[0]==list(reversed(z[0])) and ea[1]==list(reversed(z[1])),"Candidate permutation changed features");checks+=1
    return checks

class HybridRanker(nn.Module):
    def __init__(self,vocab):
        super().__init__()
        self.micro=Micro(vocab,block=384,width=128,heads=4,layers=2)
        self.facts=nn.Sequential(nn.Linear(FEATURES,64),nn.GELU(),nn.Linear(64,32),nn.GELU())
        self.head=nn.Sequential(nn.Linear(160,64),nn.GELU(),nn.Linear(64,1))
    def forward(self,x,end,facts):
        h=self.micro.features(x)[torch.arange(x.shape[0]),end]
        return self.head(torch.cat((h,self.facts(facts)),dim=-1)).squeeze(-1)

def logits(model,examples):
    rows=[r for opts,_,_ in examples for r in opts]
    feats=[f for _,fs,_ in examples for f in fs]
    width=max(map(len,rows))
    x=torch.tensor([r+[PAD]*(width-len(r)) for r in rows],dtype=torch.long)
    end=torch.tensor([len(r)-1 for r in rows],dtype=torch.long)
    features=torch.tensor(feats,dtype=torch.float32)
    result=model(x,end,features).reshape(-1,3)
    target=torch.tensor([label for _,_,label in examples],dtype=torch.long)
    return result,target

@torch.no_grad()
def evaluate(model,tok,ps,arm,*,omit=False):
    model.eval()
    ts=flatten(ps);prepared=[prepare(t,tok,arm,omit=omit) for t in ts]
    rows=[];total_loss=0.0
    for start in range(0,len(ts),8):
        batch=prepared[start:start+8];z,target=logits(model,batch)
        require(bool(torch.isfinite(z).all()),"Nonfinite scores")
        total_loss+=float(F.cross_entropy(z,target,reduction="sum"))
        for task,values in zip(ts[start:start+8],z.tolist()):
            order=sorted(range(3),key=lambda i:-values[i])
            answer=order[0] if values[order[0]]-values[order[1]]>1e-6 else None
            rows.append({"id":task["id"],"kind":task["kind"],"answer":answer,"correct":answer==task["correct"],"scores":values})
    by_kind={k:{"correct":sum(r["correct"] for r in rows if r["kind"]==k),"tasks":sum(r["kind"]==k for r in rows)} for k in KINDS}
    return {"tasks":len(rows),"correct":sum(r["correct"] for r in rows),"stable":sum(r["answer"] is not None for r in rows),
            "loss":total_loss/len(rows),"by_kind":by_kind,"rows":rows}

def compact(result):
    return {k:v for k,v in result.items() if k!="rows"}

def fit(tok,tr,va,arm,steps,seed):
    torch.manual_seed(seed);rng=random.Random(seed)
    model=HybridRanker(tok.vocab_size)
    pairs=[[prepare(t,tok,arm) for t in p["tasks"]] for p in tr]
    opt=torch.optim.AdamW(model.parameters(),lr=0.0003)
    schedule=[];history=[];best_key=None;best_state=None;best_step=0
    def record(step):
        nonlocal best_key,best_state,best_step
        r=evaluate(model,tok,va,arm);m=pair_metrics(r,va)
        history.append({"step":step,"accuracy":compact(r),"pairs":m})
        key=(-m["both_correct"],r["loss"])
        if best_key is None or key<best_key:
            best_key=key;best_step=step;best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
    record(0)
    for step in range(1,steps+1):
        while len(schedule)<4:
            order=list(range(len(pairs)));rng.shuffle(order);schedule+=order
        examples=[e for i in schedule[:4] for e in pairs[i]];schedule=schedule[4:]
        model.train();opt.zero_grad(set_to_none=True)
        z,y=logits(model,examples);loss=F.cross_entropy(z,y)
        require(bool(torch.isfinite(loss)),"Nonfinite training loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);opt.step()
        if step%40==0 or step==steps:record(step)
    model.load_state_dict(best_state)
    return model,{"selected_step":best_step,"history":history,"parameters":sum(p.numel() for p in model.parameters())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",required=True,type=Path)
    p.add_argument("--source-commit",required=True)
    p.add_argument("--arm",choices=ARMS,required=True)
    p.add_argument("--seed",type=int,required=True)
    p.add_argument("--steps",type=int,default=400)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();require(1<=a.steps<=1000,"Invalid steps")
    torch.set_num_threads(2)
    c,digest=read_curriculum(a.corpus,a.source_commit)
    tr,va,te=(c["splits"][s] for s in ("train","validation","test"))
    # One tokenizer learned from training text only; shared across the matched arms.
    tok=learn([prompt(t,o) for t in flatten(tr) for o in t["options"]],512)
    checks=preflight(c,tok)
    model,training=fit(tok,tr,va,a.arm,a.steps,a.seed)
    result=evaluate(model,tok,te,a.arm);omitted=evaluate(model,tok,te,a.arm,omit=True)
    m=pair_metrics(result,te);ablation=pair_metrics(omitted,te)
    require(ablation["both_correct"]==0 and ablation["changed_answer"]==0,"Source-free invariant failed")
    report={"format":"aha-fm-structured-ranker-9.3","mode":"synthetic-only","sourceCommit":a.source_commit,
        "corpus_sha256":digest,"counts":c["counts"],"arm":a.arm,"seed":a.seed,"gradient_updates":a.steps,
        "preflight_checks":checks,"structured_features":FEATURES,"training":training,
        "heldout":compact(result),"heldout_pairs":m,"without_source":compact(omitted),"without_source_pairs":ablation,
        "heldout_rows":result["rows"],"without_source_rows":omitted["rows"],
        "engine_numeric_values_supplied":ARMS[a.arm][1],"engine_formula_learning_claim":False,
        "position_invariance_by_construction":True,"independent_benchmark":False,
        "production_model":False,"live_game_connected":False}
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    torch.save(dict(state_dict=model.state_dict(),config=model.micro.config,merges=tok.merges,features=FEATURES,
                    mode="synthetic-only",arm=a.arm,seed=a.seed,sourceCommit=a.source_commit),a.out/"fm-structured-ranker.pt")
    brief={k:v for k,v in report.items() if k not in ("training","heldout_rows","without_source_rows")}
    brief.update(selected_step=training["selected_step"],parameters=training["parameters"])
    print("AHA_FM_STRUCTURED "+json.dumps(brief,ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    main()
