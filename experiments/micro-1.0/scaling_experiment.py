"""Fixed synthetic scaling protocol. Train before opening held-out exam."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from answer_grammar import experiment, SCALE_PRESETS
from evaluate import assess, load_exam
from generate import open_model, generate
from aha_tokenizer import BOS
from knowledge import quiz_prompt

PRESETS=("scale-base","scale-large")
SEEDS=(42,43)
STEPS=400

def grouped_test(root,checkpoint,tokenizer):
    model,tok,meta=open_model(checkpoint,tokenizer)
    if meta["mode"]!="demo":
        raise ValueError("Synthetic-only evaluation")
    rows=load_exam(root,meta["corpus_id"],meta["mode"])
    if len(rows)!=180 or any(not r["id"].startswith("grammar:") for r in rows):
        raise ValueError("Unexpected fixed test inventory")
    groups=defaultdict(list)
    for row in rows:
        if 1+len(tok.encode(quiz_prompt(row["qa"]["question"])))+32>model.config["block"]:
            raise ValueError("Evaluation would truncate prompt")
        groups[row["title"]].append(row)
    results={}
    for title,items in sorted(groups.items()):
        result=assess(items,lambda prompt:generate(model,tok,prompt,count=32,temperature=0))
        results[title]={k:result[k] for k in ("questions","correct","valid_utf8_count","empty_count")}
    return {"split":"test","questions":sum(s["questions"] for s in results.values()),
            "correct":sum(s["correct"] for s in results.values()),"skills":results}


def run(root,tokenizer,out,preset,seed):
    if preset not in PRESETS or seed not in SEEDS:
        raise ValueError("Fixed scaling protocol")
    out=Path(out)
    train=experiment(root,tokenizer,out,STEPS,seed,preset=preset)
    if train["grammar_validation"]["questions"]!=180:
        raise ValueError("Unexpected validation inventory")
    # Best checkpoint was already selected by validation answer loss only.
    checkpoint=out/"micro-best.pt"
    test=grouped_test(root,checkpoint,tokenizer)
    report={"format":"aha-scale-v1","mode":"demo","preset":preset,
            "seed":seed,"steps":STEPS,"batch_size":8,"config":train["config"],
            "parameters":train["parameters"],"corpus_id":train["corpus_id"],
            "tokenizer_sha256":hashlib.sha256(Path(tokenizer).read_bytes()).hexdigest(),
            "checkpoint_sha256":hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
            "supervised_tokens":train["supervised_tokens"],
            "best":train["best"],"validation":train["grammar_validation"],
            "test":test,"selection":"validation_answer_loss_only",
            "warning":"Fixed synthetic templates; no general language ability or production readiness demonstrated."}
    with (out/"scaling-report.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write("\n")
    return report


def compare(reports):
    keys={(r["preset"],r["seed"]) for r in reports}
    if len(reports)!=4 or keys!={(p,s) for p in PRESETS for s in SEEDS}:
        raise ValueError("All four preregistered arms required")
    for r in reports:
        if (r["format"]!="aha-scale-v1" or r["mode"]!="demo" or r["steps"]!=STEPS
                or r["batch_size"]!=8 or r["selection"]!="validation_answer_loss_only"
                or any(r["config"][k]!=v for k,v in SCALE_PRESETS[r["preset"]].items())
                or r["validation"]["split"]!="validation" or r["test"]["split"]!="test"
                or r["validation"]["questions"]!=180 or r["test"]["questions"]!=180):
            raise ValueError("Incompatible experiment protocol")
    for k in ("corpus_id","tokenizer_sha256"):
        if len({r[k] for r in reports})!=1:
            raise ValueError("Different corpus or tokenizer")
    by={(r["preset"],r["seed"]):r for r in reports}
    for seed in SEEDS:
        a,b=(by[p,seed] for p in PRESETS)
        if a["supervised_tokens"]!=b["supervised_tokens"]:
            raise ValueError("Unequal supervised token budget")
        for split in ("validation","test"):
            if {k:v["questions"] for k,v in a[split]["skills"].items()}!={k:v["questions"] for k,v in b[split]["skills"].items()}:
                raise ValueError("Different test skill inventory")
    return {"format":"aha-scale-comparison-v1","mode":"demo",
            "corpus_id":reports[0]["corpus_id"],"questions_per_split":180,
            "arms":[{"preset":p,"seed":s,"parameters":by[p,s]["parameters"],
                     "supervised_tokens":by[p,s]["supervised_tokens"],
                     "validation_correct":by[p,s]["validation"]["correct"],
                     "test_correct":by[p,s]["test"]["correct"],
                     "best_answer_loss":by[p,s]["best"]["answer_validation_loss"]}
                    for p in PRESETS for s in SEEDS],
            "default_model_changed":False,"production_ready":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    t=sub.add_parser("train")
    t.add_argument("corpus",type=Path)
    t.add_argument("tokenizer",type=Path)
    t.add_argument("--out",type=Path,required=True)
    t.add_argument("--preset",choices=PRESETS,required=True)
    t.add_argument("--seed",type=int,choices=SEEDS,required=True)
    c=sub.add_parser("compare")
    c.add_argument("reports",nargs=4,type=Path)
    c.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.command=="train":
        report=run(a.corpus,a.tokenizer,a.out,a.preset,a.seed)
        print(json.dumps({k:v for k,v in report.items() if k not in ("validation","test")},indent=2))
    else:
        result=compare([json.loads(f.read_text()) for f in a.reports])
        with a.out.open("x",encoding="utf-8") as f:
            json.dump(result,f,indent=2)
            f.write("\n")
        print(json.dumps(result,indent=2))
