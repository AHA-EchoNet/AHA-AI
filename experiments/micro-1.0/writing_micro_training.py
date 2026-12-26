"""Fixed-budget synthetic revision generation using the existing Micro transformer."""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import torch
from torch.nn import functional as F
from train import Micro
from aha_tokenizer import BOS, EOS, PAD, learn
from academy_writing_expansion import FIXTURE, EXPANSION, combine
from academy_writing_intake import fingerprint

STEPS = 160
BLOCK = 512
MAX_GENERATION = 96


def prompt(row):
    return ("Sjanger: "+row["genre"]+"\nArbeidsgrunnlag: "+row["brief"]
            +"\nFørtekst: "+row["before"]+"\nRedaksjonell instruks: "+row["feedback"]
            +"\nRevidert tekst:")


def tokenizer_for(rows):
    return learn([part for row in rows for part in (prompt(row), " "+row["after"])],512)


def encode(row,tok):
    prefix = [BOS]+tok.encode(prompt(row))
    target = tok.encode(" "+row["after"])+[EOS]
    tokens = prefix+target
    if len(tokens)-1>BLOCK or len(prefix)+MAX_GENERATION>BLOCK:
        raise ValueError("Context overflow; never silently truncate")
    # Supervise the revision, not the question. Predict first target from last prompt token.
    x=tokens[:-1]
    y=[PAD]*(len(prefix)-1)+target
    return x,y


def batch(rows):
    length=max(len(x) for x,y in rows)
    return (torch.tensor([x+[PAD]*(length-len(x)) for x,y in rows]),
            torch.tensor([y+[PAD]*(length-len(y)) for x,y in rows]))


def loss_sum(model,x,y):
    return F.cross_entropy(model(x).reshape(-1,model.config["vocab"]),
                           y.reshape(-1),ignore_index=PAD,reduction="sum")


@torch.no_grad()
def measure(model,rows):
    model.eval()
    losses,tokens=0.,0
    for start in range(0,len(rows),4):
        x,y=batch(rows[start:start+4])
        losses+=float(loss_sum(model,x,y))
        tokens+=int((y!=PAD).sum())
    value=losses/tokens
    if not math.isfinite(value):
        raise ValueError("Nonfinite evaluation")
    return dict(loss=value,target_tokens=tokens,perplexity=math.exp(value))


@torch.no_grad()
def generate_revision(model,tok,row):
    model.eval()
    ids=[BOS]+tok.encode(prompt(row))
    result=[]
    stop="length"
    for _ in range(MAX_GENERATION):
        if len(ids)>BLOCK:
            raise ValueError("Context overflow")
        logits=model(torch.tensor([ids]))[0,-1].clone()
        logits[PAD]=logits[BOS]=-torch.inf
        idx=int(logits.argmax())
        if idx==EOS:
            stop="eos"
            break
        result.append(idx)
        ids.append(idx)
    try:
        body=tok.decode(result).strip()
        valid=True
    except UnicodeDecodeError:
        body=""
        valid=False
    return dict(id=row["id"],category=row["category"],text=body,valid_utf8=valid,
                stop=stop,tokens=len(result),
                anchor_present=valid and row["required_after"] in body,
                exact_reference=valid and body==row["after"],
                unchanged=valid and body==row["before"])


def generation_report(model,tok,rows):
    results=[generate_revision(model,tok,row) for row in rows]
    return dict(count=len(results),valid_utf8=sum(r["valid_utf8"] for r in results),
                nonempty=sum(bool(r["text"]) for r in results),
                eos=sum(r["stop"]=="eos" for r in results),
                anchors=sum(r["anchor_present"] for r in results),
                exact_references=sum(r["exact_reference"] for r in results),
                unchanged=sum(r["unchanged"] for r in results),rows=results)


def run(seed=42,steps=STEPS):
    if type(steps) is not int or not 1<=steps<=STEPS:
        raise ValueError("Invalid fixed training budget")
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng=random.Random(seed)
    parts=combine(FIXTURE.read_bytes(),EXPANSION.read_bytes())
    train,holdout=parts["train"],parts["holdout"]
    # No holdout material goes to tokenizer fitting, optimization or checkpoint selection.
    tok=tokenizer_for(train)
    tr=[encode(r,tok) for r in train]
    va=[encode(r,tok) for r in holdout]
    model=Micro(tok.vocab_size,block=BLOCK,width=64,heads=4,layers=2)
    before=dict(train=measure(model,tr),holdout=measure(model,va),
                generation=generation_report(model,tok,holdout))
    initial={k:v.detach().clone() for k,v in model.state_dict().items()}
    opt=torch.optim.AdamW(model.parameters(),lr=.001)
    target_tokens=0
    for _ in range(steps):
        model.train()
        x,y=batch(rng.sample(tr,4))
        count=int((y!=PAD).sum())
        opt.zero_grad(set_to_none=True)
        loss=loss_sum(model,x,y)/count
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        target_tokens+=count
    changed=sum(not torch.equal(initial[k],v) for k,v in model.state_dict().items())
    if not changed:
        raise RuntimeError("No weight update")
    after=dict(train=measure(model,tr),holdout=measure(model,va),
               generation=generation_report(model,tok,holdout))
    report=dict(format="aha-writing-micro-3.2",mode="synthetic-only",seed=seed,steps=steps,
                train_examples=len(train),holdout_examples=len(holdout),
                train_sha256=fingerprint(train),holdout_sha256=fingerprint(holdout),
                vocabulary=tok.vocab_size,parameters=sum(p.numel() for p in model.parameters()),
                target_tokens_processed=target_tokens,changed_state_tensors=changed,
                checkpoint_selection="fixed_final_step",before=before,after=after,
                authentic_training_started=False,independent_evaluation=False,
                training_authorized=False,production_ready=False)
    return report,model,tok


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--allow-demo",action="store_true",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--steps",type=int,default=STEPS)
    a=p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    report,model,tok=run(a.seed,a.steps)
    a.out.mkdir(parents=True,exist_ok=False)
    checkpoint=a.out/"writing-micro.pt"
    torch.save(dict(config=model.config,state_dict=model.state_dict(),merges=tok.merges,
                    mode="synthetic-only",seed=a.seed,steps=a.steps,
                    train_sha256=report["train_sha256"]),checkpoint)
    restored=torch.load(checkpoint,map_location="cpu",weights_only=True)
    clone=Micro(**restored["config"])
    clone.load_state_dict(restored["state_dict"],strict=True)
    clone.eval()
    if any(not torch.equal(v,clone.state_dict()[k]) for k,v in model.state_dict().items()):
        raise RuntimeError("Checkpoint mismatch")
    report["checkpoint_sha256"]=hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    report["checkpoint_reload_verified"]=True
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    summary={k:v for k,v in report.items() if k not in ("before","after")}
    for k in ("before","after"):
        summary[k]={**report[k],"generation":{n:v for n,v in report[k]["generation"].items() if n!="rows"}}
    print("AHA_WRITING_MICRO "+json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()
