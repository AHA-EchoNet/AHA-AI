"""Train real Micro weights on balanced synthetic answer labels; evaluate untouched splits."""
import argparse
import json
import random
from collections import Counter
from pathlib import Path
import torch
from torch.nn import functional as F
from train import Micro
from aha_tokenizer import BOS,PAD,learn
from academy_reasoning_data import tasks,variants,audit
from academy_synthesis_probe import score,exam_tasks
from pilot_rights_registry import fingerprint

def encode(ts,tok,block):
    rows=[]
    for t in ts:
        for prompt,answer in variants(t):
            ids=[BOS]+tok.encode(prompt)
            target=tok.encode(answer)
            if len(ids)>block or len(target)!=1:
                raise ValueError("Prompt or label incompatible with context")
            rows.append((ids,target[0]))
    return rows

def loss(model,rows):
    length=max(len(x) for x,_ in rows)
    x=torch.tensor([x+[PAD]*(length-len(x)) for x,_ in rows],dtype=torch.long)
    y=torch.tensor([y for _,y in rows],dtype=torch.long)
    end=torch.tensor([len(x)-1 for x,_ in rows])
    return F.cross_entropy(model(x)[torch.arange(len(rows)),end],y)

@torch.no_grad()
def val_loss(model,rows):
    model.eval()
    return sum(float(loss(model,rows[i:i+16]))*len(rows[i:i+16]) for i in range(0,len(rows),16))/len(rows)

def compact(r):
    return {k:v for k,v in r.items() if k!="rows"}

def run(steps=250,seed=42):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng=random.Random(seed)
    inventory=audit()
    tr,va,te=(tasks(s) for s in ("train","validation","test"))
    authored=exam_tasks()
    # The already public 9.3 exam is an additional comparison, not a blind test.
    training_prompts=[p for t in tr+va for p,_ in variants(t)]
    for t in authored:
        for part in t["overlap_checks"]:
            if any(part.casefold() in p.casefold() for p in training_prompts):
                raise ValueError("Exact prior exam overlap")
    tok=learn([p for t in tr for p,_ in variants(t)],vocab_size=512)
    model=Micro(tok.vocab_size,block=384,width=128,heads=4,layers=2)
    train_rows=encode(tr,tok,384)
    validation_rows=encode(va,tok,384)
    before={"heldout":score(model,tok,te),"academy_exam":score(model,tok,authored)}
    initial=val_loss(model,validation_rows)
    best=initial
    best_step=0
    best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
    opt=torch.optim.AdamW(model.parameters(),lr=0.001)
    log=[dict(step=0,loss=initial)]
    # Cycle through shuffled complete balanced inventories.
    order=[]
    trained=0
    for step in range(1,steps+1):
        if len(order)<8:
            tail=order
            order=list(range(len(train_rows)))
            rng.shuffle(order)
            order=tail+order
        rows=[train_rows[i] for i in order[:8]]
        order=order[8:]
        model.train()
        opt.zero_grad(set_to_none=True)
        l=loss(model,rows)
        if not torch.isfinite(l):
            raise ValueError("Nonfinite training loss")
        l.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        trained+=len(rows)
        if step%25==0 or step==steps:
            value=val_loss(model,validation_rows)
            log.append(dict(step=step,loss=value))
            if value<best:
                best,best_step=value,step
                best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(best_state)
    after={"heldout":score(model,tok,te),"academy_exam":score(model,tok,authored)}
    return dict(format="aha-reasoning-training-9.4",mode="synthetic-only",seed=seed,
                inventory=inventory,steps=steps,supervised_answers=trained,
                parameters=sum(p.numel() for p in model.parameters()),
                initial_validation_loss=initial,best_validation_loss=best,best_step=best_step,
                validation_history=log,before=before,after=after,
                heldout_sha256=fingerprint(te),authored_exam_sha256=fingerprint(authored),
                exact_prior_exam_overlap=0,independent_benchmark=False,
                authentic_training_started=False,canonical_write=False),model,tok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=250)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    report,model,tok=run(a.steps,a.seed)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    # Research checkpoint, not a reviewed deployment checkpoint.
    torch.save(dict(config=model.config,state_dict=model.state_dict(),
                    mode="synthetic-only",merges=tok.merges,seed=a.seed),a.out/"reasoning.pt")
    brief={k:v for k,v in report.items() if k not in ("before","after","validation_history")}
    brief.update({k:{n:compact(r) for n,r in report[k].items()} for k in ("before","after")})
    print("AHA_REASONING_TRAINING "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
