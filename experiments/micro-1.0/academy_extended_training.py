"""Bidirectional Micro-derived ranker, trained on matched contrast pairs."""
import argparse
import json
import random
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from academy_content_ranker import prompt,encode,batch_loss,evaluate,validation,compact
from academy_context_pair_training import pair_metrics
from academy_extended_pairs import pairs,tasks,audit
from aha_tokenizer import PAD,learn
from pilot_rights_registry import fingerprint

class ContextEncoder(nn.Module):
    def __init__(self,vocab,width=96,block=384):
        super().__init__()
        self.config=dict(vocab=vocab,width=width,block=block)
        self.token=nn.Embedding(vocab,width,padding_idx=PAD)
        self.position=nn.Embedding(block,width)
        self.stack=nn.TransformerEncoder(
            nn.TransformerEncoderLayer(width,4,width*2,dropout=0.0,batch_first=True,
                                      norm_first=True,activation="gelu"),
            2,enable_nested_tensor=False)
        self.head=nn.Sequential(nn.LayerNorm(width*2),nn.Linear(width*2,width),
                                nn.GELU(),nn.Linear(width,1))
    def forward(self,x,end):
        mask=x==PAD
        h=self.token(x)+self.position(torch.arange(x.size(1),device=x.device))
        h=self.stack(h,src_key_padding_mask=mask)
        pooled=h.masked_fill(mask.unsqueeze(-1),0).sum(1)/(~mask).sum(1).unsqueeze(-1)
        last=h[torch.arange(x.size(0)),end]
        return self.head(torch.cat((pooled,last),dim=-1)).squeeze(-1)

def train_arm(tok,steps,seed,*,ablate=False):
    torch.manual_seed(seed)
    rng=random.Random(seed)
    model=ContextEncoder(tok.vocab_size)
    tr=[[encode(t,tok,ablate=ablate) for t in p["tasks"]] for p in pairs("train")]
    va=[encode(t,tok,ablate=ablate) for t in tasks("validation")]
    before=evaluate(model,tok,tasks("test"),ablate=ablate)
    initial=validation(model,va)
    best=initial
    best_step=0
    state={k:v.detach().clone() for k,v in model.state_dict().items()}
    opt=torch.optim.AdamW(model.parameters(),lr=.0003)
    history=[dict(step=0,loss=initial)]
    schedule=[]
    for step in range(1,steps+1):
        if len(schedule)<4:
            nxt=list(range(len(tr)))
            rng.shuffle(nxt)
            schedule+=nxt
        # Keep both sides of a contrast pair within every update.
        batch=[example for i in schedule[:4] for example in tr[i]]
        schedule=schedule[4:]
        model.train()
        opt.zero_grad(set_to_none=True)
        loss=batch_loss(model,batch)
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        if step%25==0 or step==steps:
            value=validation(model,va)
            history.append(dict(step=step,loss=value))
            if value<best:
                best,best_step=value,step
                state={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(state)
    after=evaluate(model,tok,tasks("test"),ablate=ablate)
    return dict(before=before,after=after,best_step=best_step,
                initial_validation_loss=initial,best_validation_loss=best,
                validation_history=history,parameters=sum(p.numel() for p in model.parameters())),model

def run(steps=400,seed=42):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    torch.set_num_threads(2)
    inventory=audit()
    tok=learn([prompt(t,o) for t in tasks("train") for o in t["options"]],512)
    full,model=train_arm(tok,steps,seed)
    control,_=train_arm(tok,steps,seed,ablate=True)
    ablated=evaluate(model,tok,tasks("test"),ablate=True)
    ps=pairs("test")
    metrics=dict(before=pair_metrics(full["before"],ps),
                 after=pair_metrics(full["after"],ps),
                 trained_without_passage=pair_metrics(control["after"],ps),
                 inference_without_passage=pair_metrics(ablated,ps))
    if metrics["trained_without_passage"]["both_correct"] or metrics["inference_without_passage"]["both_correct"]:
        raise RuntimeError("Invalid passage-free control")
    return dict(format="aha-extended-context-9.7",mode="synthetic-only",seed=seed,
                steps_per_arm=steps,inventory=inventory,full=full,control=control,
                inference_ablation=ablated,pair_metrics=metrics,
                heldout_sha256=fingerprint(tasks("test")),
                independent_benchmark=False,authentic_training_started=False,
                production_ready=False),model,tok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=400)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    r,model,tok=run(a.steps,a.seed)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(r,ensure_ascii=False,indent=2))
    torch.save(dict(config=model.config,state_dict=model.state_dict(),merges=tok.merges,
                    mode="synthetic-only"),a.out/"encoder.pt")
    brief={k:v for k,v in r.items() if k not in ("full","control","inference_ablation")}
    for k in ("full","control"):
        brief[k]={n:v for n,v in r[k].items() if n not in ("before","after","validation_history")}
        brief[k].update({n:compact(r[k][n]) for n in ("before","after")})
    brief["inference_ablation"]=compact(r["inference_ablation"])
    print("AHA_EXTENDED_CONTEXT "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
