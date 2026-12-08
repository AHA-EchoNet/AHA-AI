"""Synthetic context retention: same model, full context vs clipped inference."""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import torch
from torch import nn
from train import Micro, batch, total_loss, evaluate
from aha_tokenizer import BOS, EOS, PAD, checked_trainer_rows, load
from knowledge import quiz_prompt
from norwegian_context import SEPARATOR

BLOCK=256
CLIPPED=128


def prompt_ids(row,tok):
    if row["kind"]!="quiz" or not row["id"].startswith("context:"):
        raise ValueError("Context fixture only")
    early,sep,question=row["qa"]["question"].partition(SEPARATOR)
    if not sep:
        raise ValueError("Missing context delimiter")
    # Select filler length using only the common suffix, never the gold answer.
    filler=""
    sentences=(" Vinduet stod på gløtt.", " På gaten gikk folk forbi.",
               " Klokken hang over døren.", " En rolig lyd kom fra gangen.",
               " Senere ble lampen slått på.", " Utenfor beveget grenene seg.")
    for i in range(80):
        suffix=filler+SEPARATOR+question
        if len(tok.encode(suffix))>=CLIPPED+16:
            ids=[BOS]+tok.encode(quiz_prompt(early+suffix))
            if len(ids)>BLOCK-16:
                raise ValueError("Augmented question too long")
            return ids
        filler+=sentences[i%len(sentences)]
    raise ValueError("Could not construct long suffix")


def window(row,tok):
    prompt=prompt_ids(row,tok)
    answer=tok.encode(" "+row["qa"]["answer"])+[EOS]
    ids=prompt+answer
    if len(ids)-1>BLOCK:
        raise ValueError("Full answer exceeds context")
    x=ids[:-1]
    y=[PAD]*(len(prompt)-1)+answer
    return x+[PAD]*(BLOCK-len(x)),y+[PAD]*(BLOCK-len(y))


def paired(rows,tok):
    groups=defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    for members in groups.values():
        if len(members)!=2 or {r["qa"]["answer"] for r in members}!={"rød","blå"}:
            raise ValueError("Unbalanced contrast pair")
        a,b=[prompt_ids(r,tok) for r in members]
        if a==b or a[-CLIPPED:]!=b[-CLIPPED:]:
            raise ValueError("Clipped contexts must be identical")
    return groups


@torch.no_grad()
def predict(model,tok,ids,cap):
    model.eval()
    ids=list(ids)
    generated=[]
    for _ in range(12):
        scores=model(torch.tensor([ids[-cap:]],dtype=torch.long))[0,-1].clone()
        scores[PAD]=scores[BOS]=-torch.inf
        nxt=int(scores.argmax())
        if nxt==EOS:
            break
        ids.append(nxt)
        generated.append(nxt)
    try:
        return tok.decode(generated).strip().casefold().strip(" .!?;:")
    except UnicodeDecodeError:
        return None


def score(model,tok,groups,cap):
    correct=complete=0
    for members in groups.values():
        outcomes=[predict(model,tok,prompt_ids(r,tok),cap)==r["qa"]["answer"]
                  for r in members]
        correct+=sum(outcomes)
        complete+=all(outcomes)
    return {"correct":correct,"questions":2*len(groups),
            "complete_pairs":complete,"pairs":len(groups)}


def run(root,tokenizer,out,steps=500,seed=42):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    out=Path(out)
    if out.exists():
        raise FileExistsError(out)
    tok,meta=load(tokenizer)
    cid,mode,tr,train_sha=checked_trainer_rows(root,"train")
    vid,vm,va,_=checked_trainer_rows(root,"validation")
    if (mode!="demo" or vm!="demo" or vid!=cid or meta["mode"]!="demo"
            or meta["corpus_id"]!=cid or meta["train_sha256"]!=train_sha):
        raise ValueError("Pinned synthetic corpus required")
    paired(tr,tok)
    groups=paired(va,tok)
    training=[window(r,tok) for r in tr]
    validation=[window(r,tok) for r in va]
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    rng=random.Random(seed)
    model=Micro(tok.vocab_size,block=BLOCK,width=128,heads=4,layers=4)
    opt=torch.optim.AdamW(model.parameters(),lr=.001)
    initial,_=evaluate(model,validation,8)
    best=float("inf")
    state=None
    best_step=None
    for step in range(1,steps+1):
        model.train()
        x,y=batch([rng.choice(training) for _ in range(8)])
        opt.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/int((y!=PAD).sum())
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        if step%25==0 or step==steps:
            value,_=evaluate(model,validation,8)
            if value<best:
                best=value
                best_step=step
                state={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(state)
    full=score(model,tok,groups,BLOCK)
    clipped=score(model,tok,groups,CLIPPED)
    if clipped["complete_pairs"]!=0:
        raise RuntimeError("Identical clipped prompts cannot solve both contrast items")
    lengths=[len(prompt_ids(r,tok)) for r in tr+va]
    report={"mode":"demo","split":"validation","corpus_id":cid,"seed":seed,
            "parameters":sum(p.numel() for p in model.parameters()),
            "context_tokens":BLOCK,"clipped_tokens":CLIPPED,"steps":steps,
            "best_step":best_step,"initial_answer_loss":initial,"best_answer_loss":best,
            "prompt_tokens_min":min(lengths),"prompt_tokens_max":max(lengths),
            "full_context":full,"clipped_context":clipped,
            "warning":"Paired synthetic task only; not general context comprehension."}
    out.mkdir(parents=True,exist_ok=False)
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--steps",type=int,default=500)
    a=p.parse_args()
    print(json.dumps(run(a.corpus,a.tokenizer,a.out,a.steps,a.seed),ensure_ascii=False,indent=2))
