"""Order-independent candidate scoring with a matched content-ablation control."""
import argparse
from collections import Counter
from itertools import permutations
import json
import math
from pathlib import Path
import random
import torch
from torch import nn
from torch.nn import functional as F
from train import Micro
from aha_tokenizer import BOS,PAD,learn
from academy_reasoning_data import tasks,audit
from academy_synthesis_probe import exam_tasks
from pilot_rights_registry import fingerprint

BLOCK=384
def prompt(task,option,*,ablate=False):
    text="" if ablate else task["text"]
    return "Tekst: "+text+"\nSporsmal: "+task["question"]+"\nForslag: "+option+"\nVurdering:"

class Ranker(nn.Module):
    def __init__(self,vocab):
        super().__init__()
        self.micro=Micro(vocab,block=BLOCK,width=128,heads=4,layers=2)
        self.head=nn.Linear(128,1)
    def forward(self,x,end):
        features=self.micro.features(x)
        return self.head(features[torch.arange(x.size(0)),end]).squeeze(-1)

def encode(task,tok,*,ablate=False):
    options=task["options"]
    if len(options) not in (2,3) or len(set(options))!=len(options):
        raise ValueError("Invalid options")
    rows=[[BOS]+tok.encode(prompt(task,o,ablate=ablate)) for o in options]
    if any(len(r)>BLOCK for r in rows):
        raise ValueError("Context overflow")
    return rows,task["correct"]

def scores(model,rows):
    width=max(map(len,rows))
    x=torch.tensor([r+[PAD]*(width-len(r)) for r in rows],dtype=torch.long)
    end=torch.tensor([len(r)-1 for r in rows],dtype=torch.long)
    return model(x,end)

def batch_loss(model,examples):
    rows=[r for opts,_ in examples for r in opts]
    all_scores=scores(model,rows)
    losses=[]
    pos=0
    for opts,correct in examples:
        logits=all_scores[pos:pos+len(opts)]
        losses.append(F.cross_entropy(logits.unsqueeze(0),torch.tensor([correct])))
        pos+=len(opts)
    return torch.stack(losses).mean()

@torch.no_grad()
def validation(model,examples):
    model.eval()
    return sum(float(batch_loss(model,examples[i:i+8]))*len(examples[i:i+8])
               for i in range(0,len(examples),8))/len(examples)

@torch.no_grad()
def evaluate(model,tok,ts,*,ablate=False):
    model.eval()
    rows=[]
    for task in ts:
        opts,correct=encode(task,tok,ablate=ablate)
        # Score each alternative in isolation. No letter or neighboring option.
        canonical=[float(scores(model,[r])[0]) for r in opts]
        if not all(math.isfinite(v) for v in canonical):
            raise ValueError("Nonfinite candidate score")
        answers=[]
        for order in permutations(range(len(opts))):
            # The exact same candidate is scored irrespective of its list position.
            ranked=sorted(order,key=lambda i:-canonical[i])
            answers.append(None if canonical[ranked[0]]-canonical[ranked[1]]<=1e-6 else ranked[0])
        answer=answers[0] if len(set(answers))==1 else None
        rows.append(dict(id=task["id"],kind=task.get("kind",task["id"].split(":")[0]),
                         answer=answer,correct=answer==correct,
                         stable=answer is not None,scores=canonical))
    kinds={}
    for kind in sorted({r["kind"] for r in rows}):
        group=[r for r in rows if r["kind"]==kind]
        kinds[kind]=dict(tasks=len(group),correct=sum(r["correct"] for r in group))
    return dict(tasks=len(rows),correct=sum(r["correct"] for r in rows),
                stable=sum(r["stable"] for r in rows),by_kind=kinds,rows=rows)

def train_arm(tok,tr,va,te,exam,steps,seed,*,ablate=False):
    torch.manual_seed(seed)
    rng=random.Random(seed)
    model=Ranker(tok.vocab_size)
    training=[encode(t,tok,ablate=ablate) for t in tr]
    val=[encode(t,tok,ablate=ablate) for t in va]
    before=dict(heldout=evaluate(model,tok,te,ablate=ablate),
                academy=evaluate(model,tok,exam,ablate=ablate))
    initial=validation(model,val)
    best=initial
    best_step=0
    weights={k:v.detach().clone() for k,v in model.state_dict().items()}
    opt=torch.optim.AdamW(model.parameters(),lr=.0005)
    schedule=[]
    for step in range(1,steps+1):
        if len(schedule)<8:
            nxt=list(range(len(training)))
            rng.shuffle(nxt)
            schedule+=nxt
        batch=[training[i] for i in schedule[:8]]
        schedule=schedule[8:]
        model.train()
        opt.zero_grad(set_to_none=True)
        loss=batch_loss(model,batch)
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        if step%25==0 or step==steps:
            value=validation(model,val)
            if value<best:
                best,best_step=value,step
                weights={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(weights)
    after=dict(heldout=evaluate(model,tok,te,ablate=ablate),
               academy=evaluate(model,tok,exam,ablate=ablate))
    return dict(before=before,after=after,initial_validation_loss=initial,
                best_validation_loss=best,best_step=best_step,
                parameters=sum(p.numel() for p in model.parameters())),model

def run(steps=250,seed=42):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid step count")
    torch.set_num_threads(2)
    tr,va,te=(tasks(s) for s in ("train","validation","test"))
    exam=exam_tasks()
    texts=[prompt(t,o) for t in tr for o in t["options"]]
    if any(part.casefold() in text.casefold() for t in exam
           for part in t["overlap_checks"] for text in texts):
        raise ValueError("Exact Academy passage overlap")
    tok=learn(texts,512)
    full,model=train_arm(tok,tr,va,te,exam,steps,seed)
    ablated,_=train_arm(tok,tr,va,te,exam,steps,seed,ablate=True)
    # Identical trained weights, but remove passage at inference as another control.
    no_passage=dict(heldout=evaluate(model,tok,te,ablate=True),
                    academy=evaluate(model,tok,exam,ablate=True))
    return dict(format="aha-content-ranker-9.5",mode="synthetic-only",
                seed=seed,steps_per_arm=steps,inventory=audit(),
                full=full,option_only_control=ablated,inference_ablation=no_passage,
                heldout_sha256=fingerprint(te),academy_sha256=fingerprint(exam),
                position_invariance_by_construction=True,independent_benchmark=False,
                authentic_training_started=False,production_ready=False),model,tok

def compact(r):
    return {k:v for k,v in r.items() if k!="rows"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=250)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    report,model,tok=run(a.steps,a.seed)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    torch.save(dict(state_dict=model.state_dict(),config=model.micro.config,
                    merges=tok.merges,mode="synthetic-only",seed=a.seed),a.out/"ranker.pt")
    summary={k:v for k,v in report.items() if k not in ("full","option_only_control","inference_ablation")}
    for k in ("full","option_only_control"):
        arm=report[k]
        summary[k]={n:v for n,v in arm.items() if n not in ("before","after")}
        summary[k].update({n:{s:compact(r) for s,r in arm[n].items()} for n in ("before","after")})
    summary["inference_ablation"]={s:compact(r) for s,r in report["inference_ablation"].items()}
    print("AHA_CONTENT_RANKER "+json.dumps(summary,sort_keys=True))

if __name__=="__main__":
    main()
