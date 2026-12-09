"""Separate source-reading experiment; not a test of real domain expertise."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from answer_grammar import experiment
from evaluate import assess,load_exam
from generate import generate,open_model
from norwegian_domain_reading import SEP,DOMAINS
from knowledge import quiz_prompt


def score(rows,predict):
    full=assess(rows,predict)
    short=[]
    for r in rows:
        source,question=r["qa"]["question"].split(SEP)
        short.append({**r,"qa":{**r["qa"],"question":question}})
    no_source=assess(short,predict)
    def summarize(result):
        by_id={r["id"]:r for r in result["items"]}
        groups=defaultdict(list)
        domains=defaultdict(list)
        for row in rows:
            domain,j,variant,k=row["id"].split(":")[2:]
            groups[domain,j,k].append(by_id[row["id"]]["exact_match"])
            domains[domain].append(by_id[row["id"]]["exact_match"])
        answered=[r for r in result["items"] if r["expected_answer"]!="ukjent"]
        unknown=[r for r in result["items"] if r["expected_answer"]=="ukjent"]
        return {"questions":result["questions"],"correct":result["correct"],
                "answerable_correct":sum(r["exact_match"] for r in answered),
                "answerable_questions":len(answered),
                "unknown_correct":sum(r["exact_match"] for r in unknown),
                "unknown_questions":len(unknown),
                "complete_contrast_pairs":sum(all(v) for k,v in groups.items() if k[-1]!="2"),
                "contrast_pairs":sum(k[-1]!="2" for k in groups),
                "domains":{k:{"correct":sum(v),"questions":len(v)} for k,v in sorted(domains.items())}}
    return {"full_source":summarize(full),"question_only":summarize(no_source)}


def run(root,tokenizer,out,seed):
    if seed not in (42,43):
        raise ValueError("Fixed experiment seeds")
    out=Path(out)
    training=experiment(root,tokenizer,out,steps=300,seed=seed,preset="scale-base")
    model,tok,meta=open_model(out/"micro-best.pt",tokenizer)
    rows=load_exam(root,meta["corpus_id"],meta["mode"])
    if (meta["mode"]!="demo" or len(rows)!=72 or
            any(not r["id"].startswith("grammar:domain-reading:") for r in rows) or
            {r["title"].split(": ")[1] for r in rows}!={d for d,_ in DOMAINS["test"]}):
        raise ValueError("Unexpected synthetic test set")
    if any(1+len(tok.encode(quiz_prompt(r["qa"]["question"])))+16>model.config["block"] for r in rows):
        raise ValueError("Evaluation would truncate context")
    results=score(rows,lambda prompt:generate(model,tok,prompt,count=16,temperature=0))
    report={"format":"aha-domain-reading-v1","mode":"demo","seed":seed,
            "corpus_id":meta["corpus_id"],"parameters":training["parameters"],
            "training_domains":[d for d,_ in DOMAINS["train"]],
            "validation_domains":[d for d,_ in DOMAINS["validation"]],
            "test_domains":[d for d,_ in DOMAINS["test"]],
            "validation":training["grammar_validation"],**results,
            "warning":"Synthetic code lookup and abstention, not factual domain expertise. Same task template across domains.",
            "production_ready":False}
    with (out/"domain-report.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write("\n")
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,choices=(42,43),required=True)
    a=p.parse_args()
    print(json.dumps(run(a.corpus,a.tokenizer,a.out,a.seed),ensure_ascii=False,indent=2))
