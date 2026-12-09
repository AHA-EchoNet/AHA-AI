"""Synthetic-only controlled comparison of answer-targeted grammar training."""
import argparse
import hashlib
import json
import math
import random
from pathlib import Path

import torch
from torch import nn
from train import Micro, PRESETS, PROMPT_BOUNDARY, batch, total_loss, evaluate
from aha_tokenizer import BOS, EOS, PAD, checked_trainer_rows, load
from knowledge import quiz_prompt
from grammar_validation import run as grammar_eval


def answer_window(row,tok,block):
    if row["kind"]!="quiz" or not row["id"].startswith("grammar:"):
        raise ValueError("Only synthetic grammar quizzes")
    prompt=[BOS]+tok.encode(quiz_prompt(row["qa"]["question"]))
    answer=tok.encode(" "+row["qa"]["answer"])+[EOS]
    ids=prompt+answer
    if len(ids)-1>block:
        raise ValueError("Question and answer must fit full context")
    x=ids[:-1]
    # The token after the final prompt token is the first supervised target.
    y=[PAD]*(len(prompt)-1)+answer
    return x+[PAD]*(block-len(x)),y+[PAD]*(block-len(y))


SCALE_PRESETS={
    "wide-long":PRESETS["wide-long"],
    "scale-base":dict(block=256,width=128,heads=4,layers=4),
    "scale-large":dict(block=256,width=256,heads=4,layers=4),
}


def experiment(root,tokenizer,out,steps=300,seed=42,preset="wide-long"):
    if preset not in SCALE_PRESETS:
        raise ValueError("Unknown answer-training preset")
    if not 1<=steps<=2000:
        raise ValueError("Experiment steps must be 1..2000")
    out=Path(out)
    if out.exists():
        raise FileExistsError(out)
    tok,meta=load(tokenizer)
    cid,mode,tr,train_sha=checked_trainer_rows(root,"train")
    vid,vm,va,_=checked_trainer_rows(root,"validation")
    if (mode!="demo" or vm!="demo" or vid!=cid or meta["mode"]!="demo"
            or meta["corpus_id"]!=cid or meta["train_sha256"]!=train_sha):
        raise ValueError("Pinned synthetic corpus and tokenizer required")
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    rng=random.Random(seed)
    model=Micro(tok.vocab_size,**SCALE_PRESETS[preset])
    block=model.config["block"]
    training=[answer_window(r,tok,block) for r in tr]
    validation=[answer_window(r,tok,block) for r in va]
    opt=torch.optim.AdamW(model.parameters(),lr=0.001)
    initial,_=evaluate(model,validation,8)
    history=[{"step":0,"answer_validation_loss":initial}]
    best=None
    state=None
    supervised=0
    for step in range(1,steps+1):
        model.train()
        x,y=batch([rng.choice(training) for _ in range(8)])
        if preset!="wide-long":
            # Padding is never a supervised target. Trim trailing pad columns
            # identically for both scaling arms to reduce CPU time.
            active=int((x!=PAD).sum(dim=1).max())
            x,y=x[:,:active],y[:,:active]
        count=int((y!=PAD).sum())
        opt.zero_grad(set_to_none=True)
        loss=total_loss(model,x,y)/count
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite loss")
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        supervised+=count
        if step%25==0 or step==steps:
            value,_=evaluate(model,validation,8)
            if not math.isfinite(value):
                raise ValueError("Nonfinite validation loss")
            result={"step":step,"answer_validation_loss":value}
            history.append(result)
            if best is None or value<best["answer_validation_loss"]:
                best=result
                state={k:v.detach().clone() for k,v in model.state_dict().items()}
    out.mkdir(parents=True,exist_ok=False)
    checkpoint=out/"micro-best.pt"
    torch.save({"config":model.config,"corpus_id":cid,"mode":"demo",
                "quiz_tokenization":PROMPT_BOUNDARY,"objective":"answer-only-v1",
                "tokenizer_sha256":hashlib.sha256(Path(tokenizer).read_bytes()).hexdigest(),
                "step":best["step"],"validation_loss":best["answer_validation_loss"],
                "state_dict":state},checkpoint)
    scores=grammar_eval(root,checkpoint,tokenizer)
    report={"mode":"demo","corpus_id":cid,"objective":"answer-only-v1",
            "seed":seed,"steps":steps,"batch_size":8,"preset":preset,"config":model.config,
            "parameters":sum(p.numel() for p in model.parameters()),
            "supervised_tokens":supervised,"best":best,"history":history,
            "grammar_validation":scores}
    (out/"answer-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    return report


def compare(baseline,answer):
    scores=answer["grammar_validation"]
    if (baseline["corpus_id"]!=scores["corpus_id"] or baseline["mode"]!="demo"
            or scores["mode"]!="demo" or baseline["split"]!="validation"
            or scores["split"]!="validation" or baseline["questions"]!=scores["questions"]
            or set(baseline["skills"])!=set(scores["skills"])):
        raise ValueError("Different evaluation sets")
    return {"mode":"demo","split":"validation","questions":scores["questions"],
            "baseline_correct":baseline["correct"],"answer_only_correct":scores["correct"],
            "delta_correct":scores["correct"]-baseline["correct"],
            "skills":{k:{"questions":scores["skills"][k]["questions"],
                         "baseline_correct":baseline["skills"][k]["correct"],
                         "answer_only_correct":scores["skills"][k]["correct"]}
                      for k in sorted(scores["skills"])}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--steps",type=int,default=300)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    report=experiment(a.corpus,a.tokenizer,a.out,a.steps,a.seed)
    result=compare(json.loads(a.baseline.read_text()),report)
    (a.out/"comparison.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
