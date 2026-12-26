"""Context sensitivity experiment with matched passage-omission control."""
import argparse
import json
from pathlib import Path
from collections import Counter
import torch
from academy_content_ranker import train_arm, prompt, evaluate, compact
from academy_context_pairs import tasks,pairs,audit
from academy_synthesis_probe import exam_tasks
from aha_tokenizer import learn
from pilot_rights_registry import fingerprint

def pair_metrics(report,ps):
    rows={r["id"]:r for r in report["rows"]}
    by_kind={}
    for p in ps:
        a,b=(rows[t["id"]] for t in p["tasks"])
        group=by_kind.setdefault(p["kind"],Counter())
        group["pairs"]+=1
        group["both_correct"]+=int(a["correct"] and b["correct"])
        group["answer_changed"]+=int(a["answer"] is not None and b["answer"] is not None
                                     and a["answer"]!=b["answer"])
    return dict(pairs=len(ps),both_correct=sum(g["both_correct"] for g in by_kind.values()),
                answer_changed=sum(g["answer_changed"] for g in by_kind.values()),
                by_kind={k:dict(v) for k,v in sorted(by_kind.items())})

def run(steps=250,seed=42):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid step count")
    torch.set_num_threads(2)
    inventory=audit()
    tr,va,te=(tasks(s) for s in ("train","validation","test"))
    public=exam_tasks()
    tok=learn([prompt(t,o) for t in tr for o in t["options"]],512)
    full,model=train_arm(tok,tr,va,te,public,steps,seed)
    control,_=train_arm(tok,tr,va,te,public,steps,seed,ablate=True)
    ablated=evaluate(model,tok,te,ablate=True)
    ps=pairs("test")
    metrics=dict(before=pair_metrics(full["before"]["heldout"],ps),
                 after=pair_metrics(full["after"]["heldout"],ps),
                 trained_without_passage=pair_metrics(control["after"]["heldout"],ps),
                 inference_without_passage=pair_metrics(ablated,ps))
    if metrics["trained_without_passage"]["both_correct"] or metrics["inference_without_passage"]["both_correct"]:
        raise RuntimeError("Passage-free control violates identical prompt invariant")
    return dict(format="aha-context-pairs-9.6",mode="synthetic-only",
                inventory=inventory,seed=seed,steps_per_arm=steps,
                heldout_sha256=fingerprint(te),pair_metrics=metrics,
                full=full,control=control,inference_ablation=ablated,
                independent_benchmark=False,authentic_training_started=False,
                production_ready=False),model,tok

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=250)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    r,model,tok=run(a.steps,a.seed)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"report.json").write_text(json.dumps(r,ensure_ascii=False,indent=2))
    torch.save(dict(state_dict=model.state_dict(),config=model.micro.config,
                    merges=tok.merges,mode="synthetic-only",seed=a.seed),a.out/"context-ranker.pt")
    summary={k:v for k,v in r.items() if k not in ("full","control","inference_ablation")}
    for k in ("full","control"):
        summary[k]={n:v for n,v in r[k].items() if n not in ("before","after")}
        summary[k].update({n:{s:compact(x) for s,x in r[k][n].items()} for n in ("before","after")})
    summary["inference_ablation"]=compact(r["inference_ablation"])
    print("AHA_CONTEXT_PAIRS "+json.dumps(summary,sort_keys=True))

if __name__=="__main__":
    main()
