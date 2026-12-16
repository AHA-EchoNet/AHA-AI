"""FM 9.0 synthetic transfer pilot using the existing AHA Micro architecture."""
import argparse
import hashlib
import json
import random
from pathlib import Path
from collections import Counter
import torch
from train import Micro
from aha_tokenizer import learn
from academy_reasoning_data import variants
from academy_reasoning_training import encode, loss, val_loss
from academy_synthesis_probe import score

EXPECTED={"train":120,"validation":40,"test":40}
KINDS={"return_limit","load","promise","causality","followup"}
SOURCES={"src/football-player-condition.js","src/football-player-promises.js",
         "src/football-manager-decisions.js","src/football-manager-review.js"}

def require(condition,message):
    if not condition:
        raise ValueError(message)

def read_corpus(path,commit):
    raw=Path(path).read_bytes()
    require(len(raw)<=2_000_000,"Corpus exceeds size limit")
    c=json.loads(raw)
    require(c.get("format")=="fm-aha-reasoning.v1" and c.get("mode")=="synthetic-only","Wrong corpus mode")
    require(c.get("sourceRepository")=="Paradispartiet/HistoryGo-FootballManager" and c.get("sourceCommit")==commit,"Source commit mismatch")
    require(c.get("counts")==EXPECTED and set(c.get("sources",[]))==SOURCES,"Wrong inventory")
    require(set(c.get("splits",{}))==set(EXPECTED),"Wrong splits")
    ids=set()
    text_seen=set()
    families=set()
    prompts_seen=set()
    for split,count in EXPECTED.items():
        tasks=c["splits"][split]
        require(len(tasks)==count,"Wrong split count")
        local_families={t["family"] for t in tasks}
        require(len(local_families)==count//20 and not families&local_families,"Family leakage")
        families|=local_families
        require(Counter(t["kind"] for t in tasks)=={k:count//5 for k in KINDS},"Task coverage mismatch")
        for t in tasks:
            require(t["id"].startswith(split+":") and t["id"] not in ids,"Duplicate or invalid ID")
            require(t["text"].startswith("Øvingsspiller ") and len(t["text"])<=500 and t["source"] in SOURCES,"Unexpected source or non-synthetic text")
            require(t["overlap_checks"]==[t["text"]] and t["text"] not in text_seen,"Repeated source passage")
            require(type(t["correct"]) is int and 0<=t["correct"]<3 and len(t["options"])==3 and len(set(t["options"]))==3,"Invalid answer")
            ids.add(t["id"])
            text_seen.add(t["text"])
            positions=Counter()
            for prompt,answer in variants(t):
                require(prompt not in prompts_seen,"Duplicate prompt")
                prompts_seen.add(prompt)
                positions[answer]+=1
            require(positions=={"A":2,"B":2,"C":2},"Answer-position imbalance")
    return c,hashlib.sha256(raw).hexdigest()

def run(c,steps,seed):
    require(type(steps) is int and 1<=steps<=1000,"Invalid step count")
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    rng=random.Random(seed)
    tr,va,te=(c["splits"][s] for s in ("train","validation","test"))
    # Only train prompts influence vocabulary and gradients.
    tok=learn([p for t in tr for p,_ in variants(t)],vocab_size=512)
    model=Micro(tok.vocab_size,block=384,width=128,heads=4,layers=2)
    train_rows=encode(tr,tok,384)
    validation_rows=encode(va,tok,384)
    initial={k:v.detach().clone() for k,v in model.state_dict().items()}
    initial_loss=val_loss(model,validation_rows)
    best=initial_loss
    best_step=0
    best_state=initial
    optimizer=torch.optim.AdamW(model.parameters(),lr=0.001)
    log=[{"step":0,"loss":initial_loss}]
    order=[]
    answers_seen=0
    for step in range(1,steps+1):
        if len(order)<8:
            new=list(range(len(train_rows)))
            rng.shuffle(new)
            order+=new
        batch=[train_rows[i] for i in order[:8]]
        order=order[8:]
        model.train()
        optimizer.zero_grad(set_to_none=True)
        value=loss(model,batch)
        require(bool(torch.isfinite(value)),"Nonfinite train loss")
        value.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.)
        optimizer.step()
        answers_seen+=len(batch)
        if step%20==0 or step==steps:
            value=val_loss(model,validation_rows)
            log.append({"step":step,"loss":value})
            if value<best:
                best,best_step=value,step
                best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
    # Held-out evaluation is performed only after model selection.
    with torch.no_grad():
        model.load_state_dict(initial)
        model.eval()
        before=score(model,tok,te)
        model.load_state_dict(best_state)
        model.eval()
        after=score(model,tok,te)
    kinds={t["id"]:t["kind"] for t in te}
    def summarize(r):
        return {"tasks":r["tasks"],"all_orders_correct":r["correct"],"first_order_correct":r["first_order_correct"],
                "statuses":r["statuses"],"by_kind":{k:{"correct":sum(x["correct"] for x in r["rows"] if kinds[x["id"]]==k),
                "total":sum(kinds[x["id"]]==k for x in r["rows"])} for k in sorted(KINDS)}}
    report={"format":"aha-fm-micro-pilot.v1","mode":"synthetic-only","sourceCommit":c["sourceCommit"],
            "counts":c["counts"],"splitPolicy":c["splitPolicy"],"independent_benchmark":False,
            "seed":seed,"steps":steps,"gradient_updates":steps,"supervised_answer_presentations":answers_seen,
            "parameters":sum(p.numel() for p in model.parameters()),"initial_validation_loss":initial_loss,
            "best_validation_loss":best,"best_step":best_step,"validation_history":log,
            "before":summarize(before),"after":summarize(after),
            "heldout_rows_before":before["rows"],"heldout_rows_after":after["rows"],
            "production_model":False,"live_game_connected":False,"canonical_write":False}
    return report,model,tok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",required=True,type=Path)
    p.add_argument("--source-commit",required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--steps",type=int,default=160)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    corpus,digest=read_corpus(a.corpus,a.source_commit)
    report,model,tok=run(corpus,a.steps,a.seed)
    report["corpus_sha256"]=digest
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    torch.save(dict(config=model.config,state_dict=model.state_dict(),merges=tok.merges,
                    mode="synthetic-only",seed=a.seed,sourceCommit=a.source_commit),a.out/"fm-reasoning.pt")
    print("AHA_FM_MICRO "+json.dumps({k:v for k,v in report.items() if k not in ("heldout_rows_before","heldout_rows_after","validation_history")},ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    main()
