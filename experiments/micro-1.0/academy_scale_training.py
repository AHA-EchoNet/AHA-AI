"""Matched-data-budget comparison: small versus expanded synthetic curriculum."""
import argparse
import json
import random
from pathlib import Path
import torch
from academy_extended_training import ContextEncoder
from academy_content_ranker import prompt,encode,evaluate,validation,compact
from academy_context_pair_training import pair_metrics
from academy_optimization_diagnostic import paired_loss
from academy_scale_data import pairs,flatten,audit
from academy_transfer_challenge import pairs as prior_challenge
from aha_tokenizer import learn
from pilot_rights_registry import fingerprint

SEEDS=(42,43)
def fit(tok,ps,va,steps,seed,*,ablate=False):
    torch.manual_seed(seed)
    rng=random.Random(seed)
    model=ContextEncoder(tok.vocab_size)
    train=[[encode(t,tok,ablate=ablate) for t in p["tasks"]] for p in ps]
    valid=[encode(t,tok,ablate=ablate) for t in flatten(va)]
    optimizer=torch.optim.AdamW(model.parameters(),lr=.0003)
    initial=validation(model,valid)
    best=initial
    chosen=0
    weights={k:v.detach().clone() for k,v in model.state_dict().items()}
    history=[dict(step=0,loss=initial)]
    schedule=[]
    for step in range(1,steps+1):
        while len(schedule)<4:
            nxt=list(range(len(train)))
            rng.shuffle(nxt)
            schedule+=nxt
        batch=[example for i in schedule[:4] for example in train[i]]
        schedule=schedule[4:]
        model.train()
        optimizer.zero_grad(set_to_none=True)
        loss=paired_loss(model,batch,.25)
        if not torch.isfinite(loss):
            raise RuntimeError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        optimizer.step()
        if step%50==0 or step==steps:
            value=validation(model,valid)
            history.append(dict(step=step,loss=value))
            if value<best:
                best,chosen=value,step
                weights={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(weights)
    return model,dict(initial_loss=initial,best_loss=best,best_step=chosen,history=history)

def diagnostic(model,tok,ps,*,ablate=False):
    r=evaluate(model,tok,flatten(ps),ablate=ablate)
    return dict(individual=compact(r),pairs=pair_metrics(r,ps))

def run(steps=400):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    torch.set_num_threads(2)
    inventory=audit()
    tr,va,te=(pairs(s) for s in ("train","validation","test"))
    small=[p for p in tr if p["template"]==0]
    # Shared train-only tokenizer is a controlled choice; the small arm has
    # access to the full training vocabulary, but not the additional labels.
    tok=learn([prompt(t,o) for t in flatten(tr) for o in t["options"]],512)
    old=prior_challenge()
    results=[]
    for seed in SEEDS:
        torch.manual_seed(seed)
        initial=ContextEncoder(tok.vocab_size)
        row=dict(seed=seed,initial=diagnostic(initial,tok,te),arms={})
        for name,ps,ablate in (("small",small,False),("expanded",tr,False),("without_passage",tr,True)):
            model,log=fit(tok,ps,va,steps,seed,ablate=ablate)
            test=diagnostic(model,tok,te,ablate=ablate)
            transfer=diagnostic(model,tok,old,ablate=ablate)
            missing=diagnostic(model,tok,te,ablate=True)
            if missing["pairs"]["both_correct"]:
                raise RuntimeError("Passage omission invariant violated")
            row["arms"][name]=dict(train_pairs=len(ps),**log,
                                     heldout=test,previous_challenge=transfer,passage_removed=missing)
        results.append(row)
    return dict(format="aha-scale-generalization-10.0",mode="synthetic-only",
                inventory=inventory,small_train_pairs=len(small),steps_per_arm=steps,
                seeds=list(SEEDS),runs=results,heldout_sha256=fingerprint(flatten(te)),
                previous_challenge_sha256=fingerprint(flatten(old)),
                checkpoint_selection="validation_loss_only",
                independent_benchmark=False,authentic_training_started=False,
                production_ready=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=400)
    a=p.parse_args()
    r=run(a.steps)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(r,f,ensure_ascii=False,indent=2)
    brief={k:v for k,v in r.items() if k!="runs"}
    brief["runs"]=[dict(seed=r["seed"],initial=r["initial"]["pairs"],
       arms={k:dict(train_pairs=v["train_pairs"],best_step=v["best_step"],
                    best_loss=v["best_loss"],initial_loss=v["initial_loss"],
                    heldout=v["heldout"]["pairs"],previous_challenge=v["previous_challenge"]["pairs"],
                    passage_removed=v["passage_removed"]["pairs"])
             for k,v in r["arms"].items()}) for r in r["runs"]]
    print("AHA_SCALE_GENERALIZATION "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
