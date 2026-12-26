"""Synthetic optimization diagnostic: distinguish fitting, selection and transfer."""
import argparse
import json
import math
import random
from pathlib import Path

import torch
from torch.nn import functional as F
from academy_extended_training import ContextEncoder
from academy_extended_pairs import pairs,tasks,audit
from academy_content_ranker import prompt,encode,scores,validation,evaluate,compact
from academy_context_pair_training import pair_metrics
from aha_tokenizer import learn
from pilot_rights_registry import fingerprint

RATES=(0.0001,0.0003,0.001)
SEEDS=(42,43)
MEASURE=(0,5,10,25,50,100,150,200)

def paired_loss(model,examples,margin_weight=0.0):
    """Use within-task candidate CE, optionally add a matched-pair margin penalty."""
    flat=[r for opts,_ in examples for r in opts]
    z=scores(model,flat)
    if len(examples)%2 or any(len(opts)!=2 for opts,_ in examples):
        raise ValueError("Complete binary contrast pairs required")
    logits=z.reshape(-1,2)
    target=torch.tensor([correct for _,correct in examples],dtype=torch.long)
    ce=F.cross_entropy(logits,target)
    margins=logits.gather(1,target[:,None]).squeeze(1)-logits.gather(1,(1-target)[:,None]).squeeze(1)
    return ce+margin_weight*F.relu(1.0-margins).mean()

def flatten(ps):
    return [t for p in ps for t in p["tasks"]]

def metrics(model,tok,ps):
    ts=flatten(ps)
    report=evaluate(model,tok,ts)
    encoded=[encode(t,tok) for t in ts]
    return dict(loss=validation(model,encoded),correct=report["correct"],tasks=report["tasks"],
                **{k:v for k,v in pair_metrics(report,ps).items() if k!="by_kind"})

def fit(tok,train_pairs,val_pairs,steps,seed,lr,margin_weight):
    torch.manual_seed(seed)
    rng=random.Random(seed)
    model=ContextEncoder(tok.vocab_size)
    prepared=[[encode(t,tok) for t in p["tasks"]] for p in train_pairs]
    schedule=[]
    opt=torch.optim.AdamW(model.parameters(),lr=lr)
    measurements=[]
    best=None
    weights=None
    def measure(step):
        nonlocal best,weights
        row=dict(step=step,train=metrics(model,tok,train_pairs),
                 validation=metrics(model,tok,val_pairs))
        measurements.append(row)
        if best is None or row["validation"]["loss"]<best["validation"]["loss"]:
            best=row
            weights={k:v.detach().clone() for k,v in model.state_dict().items()}
    measure(0)
    for step in range(1,steps+1):
        while len(schedule)<4:
            nxt=list(range(len(prepared)))
            rng.shuffle(nxt)
            schedule+=nxt
        batch=[example for i in schedule[:4] for example in prepared[i]]
        schedule=schedule[4:]
        model.train()
        opt.zero_grad(set_to_none=True)
        loss=paired_loss(model,batch,margin_weight)
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite optimization loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        if step in MEASURE or step==steps:
            measure(step)
    final=measurements[-1]
    model.load_state_dict(weights)
    return dict(seed=seed,lr=lr,margin_weight=margin_weight,measurements=measurements,
                selected_step=best["step"],selected_validation=best["validation"],
                final_training=final["train"]),model

def run(steps=200):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    torch.set_num_threads(2)
    inventory=audit()
    tr,va,te=(pairs(s) for s in ("train","validation","test"))
    tok=learn([prompt(t,o) for t in flatten(tr) for o in t["options"]],512)
    # Deliberate same-set fitting check; never label this a held-out score.
    tiny=tr[:8]
    memorization,_=fit(tok,tiny,tiny,steps,42,.001,0.25)
    arms=[]
    best=None
    selected=None
    # Prespecified grid. Select across arms using validation only; test once.
    configs=[(lr,0.0) for lr in RATES]+[(.0003,.25)]
    for seed in SEEDS:
        for lr,margin in configs:
            result,model=fit(tok,tr,va,steps,seed,lr,margin)
            arms.append(result)
            if best is None or result["selected_validation"]["loss"]<best["selected_validation"]["loss"]:
                best=result
                selected={k:v.detach().clone() for k,v in model.state_dict().items()}
    model=ContextEncoder(tok.vocab_size)
    model.load_state_dict(selected)
    held=evaluate(model,tok,flatten(te))
    ablated=evaluate(model,tok,flatten(te),ablate=True)
    holdout=pair_metrics(held,te)
    without=pair_metrics(ablated,te)
    if without["both_correct"]:
        raise RuntimeError("Passage-free invariant violated")
    return dict(format="aha-optimization-diagnostic-9.8",mode="synthetic-only",
                inventory=inventory,steps_per_arm=steps,arms=arms,
                tiny_fit=memorization,selection=dict(seed=best["seed"],lr=best["lr"],
                    margin_weight=best["margin_weight"],step=best["selected_step"],
                    validation=best["selected_validation"]),
                heldout=held,heldout_pairs=holdout,without_passage=ablated,
                without_passage_pairs=without,heldout_sha256=fingerprint(flatten(te)),
                repeated_diagnostic=True,independent_benchmark=False,
                authentic_training_started=False,production_ready=False),model,tok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=200)
    a=p.parse_args()
    r,model,tok=run(a.steps)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(r,ensure_ascii=False,indent=2))
    torch.save(dict(config=model.config,state_dict=model.state_dict(),merges=tok.merges,
                    mode="synthetic-only"),a.out/"selected.pt")
    brief={k:v for k,v in r.items() if k not in ("arms","tiny_fit","heldout","without_passage")}
    brief["arms"]=[{k:v for k,v in x.items() if k!="measurements"} for x in r["arms"]]
    brief["tiny_fit"]={k:v for k,v in r["tiny_fit"].items() if k!="measurements"}
    brief["heldout"]=compact(r["heldout"])
    brief["without_passage"]=compact(r["without_passage"])
    print("AHA_OPTIMIZATION_DIAGNOSTIC "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
