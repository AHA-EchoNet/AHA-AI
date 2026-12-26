"""Paired fixed-update writing experiment: 32 vs 64 synthetic examples."""
import argparse
import hashlib
import json
import random
from pathlib import Path

import torch
from writing_micro_training import (Micro, BLOCK, STEPS, PAD, tokenizer_for,
    encode, batch, loss_sum, measure, generation_report)
from writing_diagnostics import diagnostics, summarize, words
from academy_writing_scale import FIXTURE, EXPANSION, NEW, assemble
from academy_writing_expansion import combine
from academy_writing_intake import fingerprint


def inventory():
    base,expansion,new=(p.read_bytes() for p in (FIXTURE,EXPANSION,NEW))
    old=combine(base,expansion)
    expanded=assemble(base,expansion,new)
    small=old["train"]
    large=expanded["train"]
    fresh=expanded["fresh_development"]
    examined=expanded["examined_holdout"]
    if (len(small),len(large),len(fresh),len(examined))!=(32,64,8,16):
        raise ValueError("Unexpected split size")
    if large[:len(small)]!=small or examined!=old["holdout"]:
        raise ValueError("Original examples changed")
    groups=[{r["group"] for r in rows} for rows in (large,fresh,examined)]
    if sum(map(len,groups))!=len(set.union(*groups)):
        raise ValueError("Group leakage")
    return small,large,fresh,examined


def state_digest(model):
    h=hashlib.sha256()
    for name,value in sorted(model.state_dict().items()):
        h.update(name.encode("utf-8")+b"\0")
        h.update(str(value.dtype).encode("ascii")+b"\0")
        h.update(str(tuple(value.shape)).encode("ascii")+b"\0")
        # Raw tensor bytes without the optional NumPy dependency.
        h.update(bytes(value.detach().cpu().contiguous().reshape(-1).view(torch.uint8).tolist()))
    return h.hexdigest()


def scores(model,tok,rows,train):
    encoded=[encode(r,tok) for r in rows]
    gen=generation_report(model,tok,rows)
    tasks={r["id"]:r for r in rows}
    refs={" ".join(words(r["after"])) for r in train}
    details=[dict(id=r["id"],**diagnostics(tasks[r["id"]],r["text"],refs))
             for r in gen["rows"]]
    return dict(prediction=measure(model,encoded),generation=gen,
                diagnostics=summarize(details))


def fit_arm(train,tok,seed,steps,*,width=64,layers=2):
    torch.manual_seed(seed)
    rng=random.Random(seed)
    model=Micro(tok.vocab_size,block=BLOCK,width=width,heads=4,layers=layers)
    initial=state_digest(model)
    encoded=[encode(r,tok) for r in train]
    before=measure(model,encoded)
    opt=torch.optim.AdamW(model.parameters(),lr=.001)
    target_tokens=0
    for _ in range(steps):
        model.train()
        x,y=batch(rng.sample(encoded,4))
        n=int((y!=PAD).sum())
        opt.zero_grad(set_to_none=True)
        loss=loss_sum(model,x,y)/n
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite training loss")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        opt.step()
        target_tokens+=n
    final=state_digest(model)
    if initial==final:
        raise RuntimeError("Model did not learn")
    return model,dict(initial_sha256=initial,final_sha256=final,
                      examples=len(train),train_sha256=fingerprint(train),
                      before_train=before,after_train=measure(model,encoded),
                      target_tokens_processed=target_tokens)


def run(seed=42,steps=STEPS):
    if type(steps) is not int or not 1<=steps<=STEPS:
        raise ValueError("Invalid fixed training budget")
    torch.set_num_threads(2)
    small,large,fresh,examined=inventory()
    # One tokenizer fitted only on the shared original train subset.
    tok=tokenizer_for(small)
    torch.manual_seed(seed)
    baseline=Micro(tok.vocab_size,block=BLOCK,width=64,heads=4,layers=2)
    baseline_sha=state_digest(baseline)
    arms={}
    models={}
    for name,train in (("base32",small),("expanded64",large)):
        model,info=fit_arm(train,tok,seed,steps)
        if info["initial_sha256"]!=baseline_sha:
            raise RuntimeError("Unmatched start weights")
        # Evaluation happens only after fixed training, no model selection.
        info["fresh"]=scores(model,tok,fresh,train)
        info["examined"]=scores(model,tok,examined,train)
        arms[name]=info
        models[name]=model
    refs={" ".join(words(r["after"])) for r in large}
    copy=summarize([diagnostics(r,r["before"],refs) for r in fresh])
    report=dict(format="aha-writing-scale-experiment-3.5",mode="synthetic-only",
                seed=seed,steps_per_arm=steps,batch_size=4,
                samples_per_arm=steps*4,parameters=sum(p.numel() for p in baseline.parameters()),
                vocabulary=tok.vocab_size,tokenizer_sha256=fingerprint(tok.merges),
                fresh_sha256=fingerprint(fresh),examined_sha256=fingerprint(examined),
                tokenizer_scope="shared_base32_only",matched_initial_weights=True,
                baseline_fresh=scores(baseline,tok,fresh,small),arms=arms,copy_control=copy,
                fixed_final_step=True,matched_update_count=True,
                matched_target_token_count=False,independent_evaluation=False,
                authentic_training_started=False,production_ready=False)
    return report,models,tok


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--allow-demo",action="store_true",required=True)
    p.add_argument("--seed",type=int,choices=(42,73),default=42)
    p.add_argument("--steps",type=int,default=STEPS)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    report,models,tok=run(a.seed,a.steps)
    a.out.mkdir(parents=True,exist_ok=False)
    for name,model in models.items():
        path=a.out/(name+".pt")
        torch.save(dict(config=model.config,state_dict=model.state_dict(),
                        merges=tok.merges,mode="synthetic-only",seed=a.seed,
                        train_sha256=report["arms"][name]["train_sha256"]),path)
        restored=torch.load(path,map_location="cpu",weights_only=True)
        clone=Micro(**restored["config"])
        clone.load_state_dict(restored["state_dict"],strict=True)
        if state_digest(clone)!=report["arms"][name]["final_sha256"]:
            raise RuntimeError("Checkpoint reload mismatch")
        report["arms"][name]["checkpoint_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
        report["arms"][name]["checkpoint_reload_verified"]=True
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    summary={k:v for k,v in report.items() if k not in ("arms","baseline_fresh")}
    summary["baseline_fresh"]=report["baseline_fresh"]["prediction"]
    summary["arms"]={name:{**{k:v for k,v in arm.items() if k not in ("fresh","examined")},
                           "fresh":arm["fresh"]["prediction"],
                           "diagnostics":arm["fresh"]["diagnostics"]}
                     for name,arm in report["arms"].items()}
    print("AHA_WRITING_SCALE "+json.dumps(summary,sort_keys=True))
    for name,arm in report["arms"].items():
        for row in arm["fresh"]["generation"]["rows"]:
            print("AHA_WRITING_SCALE_SAMPLE "+json.dumps(dict(arm=name,**row),ensure_ascii=False))


if __name__=="__main__":
    main()
