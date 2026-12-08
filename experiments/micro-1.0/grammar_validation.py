"""Skill-level validation for the synthetic grammar fixture."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import torch
from generate import generate, open_model
from evaluate import assess, load_validation_questions


def run(corpus, checkpoint, tokenizer):
    torch.set_num_threads(2)
    model,tok,meta=open_model(checkpoint,tokenizer)
    if meta["mode"]!="demo":
        raise ValueError("Synthetic grammar fixture only")
    rows=load_validation_questions(corpus,meta["corpus_id"],meta["mode"])
    groups=defaultdict(list)
    for row in rows:
        if not row["id"].startswith("grammar:"):
            raise ValueError("Unexpected validation source")
        groups[row["title"]].append(row)
    results={}
    for title,items in sorted(groups.items()):
        r=assess(items,lambda prompt:generate(model,tok,prompt,count=32,temperature=0))
        results[title]={k:r[k] for k in ("questions","correct","exact_match_rate","empty_count","valid_utf8_count")}
    return {"mode":"demo","split":"validation","corpus_id":meta["corpus_id"],
            "skills":results,"questions":sum(x["questions"] for x in results.values()),
            "correct":sum(x["correct"] for x in results.values())}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("checkpoint",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=run(a.corpus,a.checkpoint,a.tokenizer)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
