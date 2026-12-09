"""Evaluate paired dialogue questions, without retrieval or gold answers in prompts."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import torch
from generate import generate, open_model
from evaluate import assess, load_validation_questions
from aha_tokenizer import BOS


def run(root,checkpoint,tokenizer):
    torch.set_num_threads(2)
    model,tok,meta=open_model(checkpoint,tokenizer)
    if meta["mode"]!="demo":
        raise ValueError("Synthetic dialogue only")
    rows=load_validation_questions(root,meta["corpus_id"],"demo")
    groups=defaultdict(list)
    for r in rows:
        if not r["id"].startswith("grammar:dialogue:"):
            raise ValueError("Unexpected dialogue row")
        groups[r["group_id"]].append(r)
    if any(len(g)!=4 for g in groups.values()):
        raise ValueError("Each group must contain both time questions for both colors")
    def predict(prompt):
        if 1+len(tok.encode(prompt))+12>model.config["block"]:
            raise ValueError("Dialogue prompt exceeds context budget")
        return generate(model,tok,prompt,count=12,temperature=0)
    result=assess(rows,predict)
    correct={r["id"]:r["exact_match"] for r in result["items"]}
    return {"mode":"demo","split":"validation","corpus_id":meta["corpus_id"],
            "questions":len(rows),"correct":result["correct"],
            "groups":len(groups),"complete_groups":sum(
                all(correct[r["id"]] for r in g) for g in groups.values()),
            "by_time":{title:{"questions":sum(r["title"]==title for r in rows),
                             "correct":sum(correct[r["id"]] for r in rows if r["title"]==title)}
                       for title in sorted({r["title"] for r in rows})},
            "warning":"Current prompt only; not persistent conversation memory."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("checkpoint",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    report=run(a.corpus,a.checkpoint,a.tokenizer)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
