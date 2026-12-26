"""Compare synthetic Micro learning curves with matched seeds and tokenizers."""
import argparse
import json
import math
from pathlib import Path
import statistics
import sys

from private_pilot_run import run, private_write, json_bytes
from pilot_training_plan import config
from library_readiness import private_destination

VERSION = "4.9"
PRESETS = ("small", "wide-long")


def summarize_pair(a,b):
    if any(r["mode"]!="synthetic-only" or r["status"]!="complete"
           or r["authentic_training_started"] is not False for r in (a,b)):
        raise ValueError("Expected complete synthetic runs")
    if a["dataset_sha256"]!=b["dataset_sha256"]:
        raise ValueError("Different dataset")
    if (a["configuration"]["preset"],b["configuration"]["preset"])!=PRESETS:
        raise ValueError("Unexpected architecture comparison")
    comparable=lambda r:{k:v for k,v in r["configuration"].items() if k not in ("preset","architecture")}
    if comparable(a)!=comparable(b):
        raise ValueError("Different training settings")
    if a["binding"]["tokenizer_sha256"]!=b["binding"]["tokenizer_sha256"]:
        raise ValueError("Different tokenizer")
    if a["validation_tokens"]!=b["validation_tokens"]:
        raise ValueError("Different validation token count")
    if a["planned_steps"]!=b["planned_steps"] or a["completed_steps"]!=b["completed_steps"]:
        raise ValueError("Different step budget")
    curves=[]
    for r in (a,b):
        h=r["history"]
        if (not h or h[0]["step"]!=0 or h[-1]["step"]!=r["planned_steps"]
                or any(not math.isfinite(x["validation_loss"]) or x["validation_loss"]<0 for x in h)
                or any(x["step"]>=y["step"] for x,y in zip(h,h[1:]))):
            raise ValueError("Invalid learning curve")
        curves.append(h)
    if [r["step"] for r in curves[0]] != [r["step"] for r in curves[1]]:
        raise ValueError("Different validation schedule")
    result={}
    for preset,r in zip(PRESETS,(a,b)):
        h=r["history"]
        initial,final=h[0]["validation_loss"],h[-1]["validation_loss"]
        best=min(h,key=lambda x:x["validation_loss"])
        result[preset]=dict(parameters=r["parameters"],tokens_processed=r["tokens_processed"],
                            initial_nll=initial,final_nll=final,delta_nll=final-initial,
                            best_nll=best["validation_loss"],best_step=best["step"],
                            history=h,checkpoint_sha256=r["checkpoint_sha256"])
    return dict(models=result,final_nll_difference=result["wide-long"]["final_nll"]-result["small"]["final_nll"],
                best_nll_difference=result["wide-long"]["best_nll"]-result["small"]["best_nll"],
                equal_training_token_budget=a["tokens_processed"]==b["tokens_processed"],
                tokenizer_sha256=a["binding"]["tokenizer_sha256"],dataset_sha256=a["dataset_sha256"])


def aggregate(pairs):
    if not pairs or len({p["seed"] for p in pairs})!=len(pairs):
        raise ValueError("Provide distinct paired seeds")
    if len({p["tokenizer_sha256"] for p in pairs})!=1:
        raise ValueError("Inconsistent tokenizers")
    if any(p["dataset_sha256"]!=pairs[0]["dataset_sha256"] for p in pairs):
        raise ValueError("Inconsistent datasets")
    stats={}
    for name in PRESETS:
        values=[p["models"][name]["final_nll"] for p in pairs]
        stats[name]=dict(mean_final_nll=statistics.mean(values),min_final_nll=min(values),
                         max_final_nll=max(values),sample_sd=statistics.stdev(values) if len(values)>1 else None)
    differences=[p["final_nll_difference"] for p in pairs]
    return dict(version=VERSION,mode="synthetic-only",seeds=len(pairs),models=stats,
                mean_paired_final_difference=statistics.mean(differences),
                wide_lower_final=sum(x<0 for x in differences),
                small_lower_final=sum(x>0 for x in differences),
                tied_final=sum(x==0 for x in differences),
                equal_training_token_budget=all(p["equal_training_token_budget"] for p in pairs),
                pairs=pairs,held_out_exam_run=False,authentic_training_started=False,production_ready=False)


def experiment(out,steps=10,seeds=(42,43,44),interval=2):
    seeds=tuple(seeds)
    if not 1<=len(seeds)<=5 or len(set(seeds))!=len(seeds) or type(steps)is not int or not 1<=steps<=100:
        raise ValueError("Synthetic lab budget exceeded")
    settings=[(seed,preset,config(preset=preset,steps=steps,batch=2,seed=seed,vocab=280,interval=interval))
              for seed in seeds for preset in PRESETS]
    root=private_destination(out)
    if not root.parent.is_dir():
        raise ValueError("Existing private parent required")
    root.mkdir(mode=0o700,exist_ok=False)
    reports={}
    for seed,preset,cfg in settings:
        reports[seed,preset]=run(root/f"{preset}-{seed}",cfg)
    pairs=[dict(seed=seed,**summarize_pair(reports[seed,"small"],reports[seed,"wide-long"])) for seed in seeds]
    result=aggregate(pairs)
    private_write(root/"comparison.json",json_bytes(result))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--synthetic-only",action="store_true",required=True)
    p.add_argument("--steps",type=int,default=10)
    p.add_argument("--seeds",type=int,nargs="+",default=[42,43,44])
    p.add_argument("--interval",type=int,default=2)
    a=p.parse_args()
    report=experiment(a.out,a.steps,a.seeds,a.interval)
    print("AHA_LEARNING_LAB "+json.dumps(report,sort_keys=True))


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Learning lab failed: "+type(exc).__name__)
