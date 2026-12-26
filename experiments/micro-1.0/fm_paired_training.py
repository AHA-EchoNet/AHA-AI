"""FM 9.2: matched paired evidence training, fresh held-out families and wording."""
import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path
import torch
from torch.nn import functional as F

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"knowledge"))
from aha_tokenizer import learn
from academy_content_ranker import Ranker,prompt,encode,scores,evaluate,compact,validation
from fm_ranker_pilot import pair_metrics
from fm_reasoning_pilot import require

COUNTS={"train":192,"validation":48,"test":48}
KINDS={"return_limit","load","promise","followup"}
SOURCES={"src/football-manager-decisions.js","src/football-player-promises.js","src/football-manager-review.js"}
ARMS={"paired_ce":(0.0,False),"paired_margin":(0.35,False),"no_source_control":(0.0,True)}

def flatten(ps):
    return [t for p in ps for t in p["tasks"]]

def read_curriculum(path,commit):
    raw=Path(path).read_bytes()
    require(len(raw)<3_000_000,"Curriculum too large")
    c=json.loads(raw)
    require(c.get("format")=="fm-aha-paired-curriculum.v1" and c.get("mode")=="synthetic-only" and c.get("sourceCommit")==commit,"Invalid provenance")
    require(set(c["sources"])==SOURCES and set(c["splits"])==set(COUNTS),"Invalid sources or splits")
    require(c["counts"]=={s:{"pairs":n,"tasks":2*n} for s,n in COUNTS.items()},"Invalid counts")
    families=set(); ids=set(); passages=set(); pair_ids=set()
    for split,n in COUNTS.items():
        ps=c["splits"][split]
        local={p["family"] for p in ps}
        require(len(ps)==n and len(local)==n//12 and not families&local,"Family leakage or inventory mismatch")
        families|=local
        require(Counter(p["kind"] for p in ps)=={k:n//4 for k in KINDS},"Kind coverage mismatch")
        for p in ps:
            require(p["id"] not in pair_ids and len(p["tasks"])==2,"Invalid pair")
            pair_ids.add(p["id"])
            a,b=p["tasks"]
            require(a["question"]==b["question"] and a["options"]==b["options"] and a["correct"]!=b["correct"],"Noncontrast pair")
            for t in (a,b):
                require(t["id"].startswith(split+":") and t["id"] not in ids and t["text"] not in passages,"Duplicate task or evidence")
                require(t["family"]==p["family"] and t["kind"]==p["kind"] and t["source"] in SOURCES,"Invalid task provenance")
                require(t["text"].startswith("Øvingsspiller ") and t["overlap_checks"]==[t["text"]],"Nonfictional or malformed task")
                require(len(t["options"])==3 and len(set(t["options"]))==3 and type(t["correct"]) is int and 0<=t["correct"]<3,"Invalid options")
                ids.add(t["id"]);passages.add(t["text"])
    return c,hashlib.sha256(raw).hexdigest()

def preflight(tok,c):
    checks=0
    for ps in c["splits"].values():
        for p in ps:
            a,b=p["tasks"]
            ea,eb=encode(a,tok),encode(b,tok)
            require(ea[0]!=eb[0],"Evidence difference lost")
            require(encode(a,tok,ablate=True)[0]==encode(b,tok,ablate=True)[0],"Source-free mismatch")
            require(ea[1]!=eb[1],"Answer contrast lost")
            checks+=3
    return checks

def loss_for_pairs(model,batch,margin_weight):
    examples=[e for pair in batch for e in pair]
    logits=scores(model,[row for opts,_ in examples for row in opts]).reshape(-1,3)
    target=torch.tensor([correct for _,correct in examples],dtype=torch.long)
    ce=F.cross_entropy(logits,target)
    # Both halves are in the same batch. Each correct alternative must outrank
    # the other half's answer as well as the third distractor.
    correct=logits.gather(1,target[:,None]).squeeze(1)
    rival=logits.masked_fill(F.one_hot(target,3).bool(),float("-inf")).max(dim=1).values
    return ce+margin_weight*F.relu(1.0-correct+rival).mean()

def measure(model,tok,ps,encoded,*,ablate=False):
    result=evaluate(model,tok,flatten(ps),ablate=ablate)
    return {"loss":validation(model,[x for p in encoded for x in p]),
            "accuracy":compact(result),"pairs":pair_metrics(result,ps)}

def fit(tok,tr,va,steps,seed,margin,ablate):
    torch.manual_seed(seed)
    rng=random.Random(seed)
    model=Ranker(tok.vocab_size)
    training=[[encode(t,tok,ablate=ablate) for t in p["tasks"]] for p in tr]
    val=[[encode(t,tok,ablate=ablate) for t in p["tasks"]] for p in va]
    opt=torch.optim.AdamW(model.parameters(),lr=0.0003)
    schedule=[];log=[];best_key=None;best_state=None;best_step=0
    def record(step):
        nonlocal best_key,best_state,best_step
        r=measure(model,tok,va,val,ablate=ablate)
        log.append({"step":step,**r})
        # Validation-only model selection prioritizes complete evidence pairs.
        key=(-r["pairs"]["both_correct"],r["loss"])
        if best_key is None or key<best_key:
            best_key=key;best_step=step
            best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
    record(0)
    for step in range(1,steps+1):
        while len(schedule)<4:
            order=list(range(len(training)));rng.shuffle(order);schedule+=order
        batch=[training[i] for i in schedule[:4]];schedule=schedule[4:]
        model.train();opt.zero_grad(set_to_none=True)
        loss=loss_for_pairs(model,batch,margin)
        require(bool(torch.isfinite(loss)),"Nonfinite loss")
        loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);opt.step()
        if step%40==0 or step==steps:record(step)
    model.load_state_dict(best_state)
    return model,{"selected_step":best_step,"validation":log,"parameters":sum(p.numel() for p in model.parameters())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",required=True,type=Path)
    p.add_argument("--source-commit",required=True)
    p.add_argument("--arm",choices=ARMS,required=True)
    p.add_argument("--seed",required=True,type=int)
    p.add_argument("--steps",type=int,default=320)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    require(1<=a.steps<=1000,"Invalid steps")
    torch.set_num_threads(2)
    c,digest=read_curriculum(a.corpus,a.source_commit)
    tr,va,te=(c["splits"][s] for s in ("train","validation","test"))
    tok=learn([prompt(t,o) for t in flatten(tr) for o in t["options"]],512)
    checks=preflight(tok,c)
    margin,ablate=ARMS[a.arm]
    model,training=fit(tok,tr,va,a.steps,a.seed,margin,ablate)
    # Test is read for reporting only, after checkpoint selection.
    full=evaluate(model,tok,flatten(te),ablate=ablate)
    omitted=evaluate(model,tok,flatten(te),ablate=True)
    full_pairs=pair_metrics(full,te);omitted_pairs=pair_metrics(omitted,te)
    require(omitted_pairs["both_correct"]==0 and omitted_pairs["changed_answer"]==0,"Source-free control invariant violated")
    if ablate:require(full_pairs["both_correct"]==0,"Ablated arm violates contrast invariant")
    report={"format":"aha-fm-paired-training-9.2","mode":"synthetic-only","sourceCommit":a.source_commit,
        "corpus_sha256":digest,"counts":c["counts"],"preflight_checks":checks,
        "arm":a.arm,"seed":a.seed,"gradient_updates":a.steps,"paired_examples_presented":a.steps*4,
        "margin_weight":margin,"position_invariance_by_construction":True,
        "independent_benchmark":False,"test_template_held_out":True,
        "production_model":False,"live_game_connected":False,
        "training":training,"heldout":compact(full),"heldout_pairs":full_pairs,
        "without_source":compact(omitted),"without_source_pairs":omitted_pairs,
        "heldout_rows":full["rows"],"without_source_rows":omitted["rows"]}
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    torch.save(dict(state_dict=model.state_dict(),config=model.micro.config,merges=tok.merges,
                    mode="synthetic-only",arm=a.arm,seed=a.seed,sourceCommit=a.source_commit),a.out/"fm-paired-ranker.pt")
    print("AHA_FM_PAIRED "+json.dumps({k:v for k,v in report.items() if k not in ("heldout_rows","without_source_rows") and k!="training"}|{"selected_step":training["selected_step"],"parameters":training["parameters"]},ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    main()
