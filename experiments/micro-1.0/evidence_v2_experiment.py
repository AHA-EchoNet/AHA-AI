"""Train a fresh model and evaluate held-out evidence reading, no-source and abstention."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from answer_grammar import experiment
from evaluate import assess,load_exam,normalized
from generate import generate,open_model
from norwegian_evidence_v2 import SEP,DOMAINS,TEMPLATES
from knowledge import quiz_prompt


def score(rows,predict):
    full=assess(rows,predict)
    # In the no-source condition every question is actually unanswerable.
    # Retain original labels only for the counterfactual contrast diagnostic.
    stripped=[{**r,"qa":{**r["qa"],"question":"Ingen kildetekst."+SEP+r["qa"]["question"].split(SEP)[1]}}
              for r in rows]
    no_source=assess(stripped,predict)
    def summary(result):
        by_id={r["id"]:r for r in result["items"]}
        pairs=defaultdict(list)
        kinds=defaultdict(list)
        templates=defaultdict(list)
        for row in rows:
            domain,j,template,variant,k=row["id"].split(":")[2:]
            hit=by_id[row["id"]]["exact_match"]
            pairs[domain,j,template,k].append(hit)
            kinds[k].append(hit)
            templates[template].append(hit)
        if any(len(v)!=2 for v in pairs.values()):
            raise ValueError("Incomplete contrast pairs")
        return {"questions":result["questions"],"correct_against_original_gold":result["correct"],
                "answerable_correct":sum(kinds["0"]+kinds["1"]),
                "answerable_questions":len(kinds["0"]+kinds["1"]),
                "missing_person_correct":sum(kinds["2"]),"missing_person_questions":len(kinds["2"]),
                "missing_attribute_correct":sum(kinds["3"]),"missing_attribute_questions":len(kinds["3"]),
                "complete_contrast_pairs":sum(all(v) for k,v in pairs.items() if k[-1] in ("0","1")),
                "contrast_pairs":sum(k[-1] in ("0","1") for k in pairs),
                "unknown_answers":sum(normalized(r["generated_answer"])=="ukjent" for r in result["items"]),
                "templates":{k:{"correct":sum(v),"questions":len(v)} for k,v in sorted(templates.items())}}
    return {"full_source":summary(full),"no_source":summary(no_source),
            "no_source_expected_all_unknown":len(rows)}


def run(root,tokenizer,out,seed):
    out=Path(out)
    training=experiment(root,tokenizer,out,steps=800,seed=seed,preset="scale-base")
    model,tok,meta=open_model(out/"micro-best.pt",tokenizer)
    rows=load_exam(root,meta["corpus_id"],meta["mode"])
    if (meta["mode"]!="demo" or len(rows)!=192 or
            any(not r["id"].startswith("grammar:evidence-v2:") for r in rows) or
            {r["id"].split(":")[2] for r in rows}!={d for d,_ in DOMAINS["test"]} or
            {r["id"].split(":")[4] for r in rows}!=set(TEMPLATES["test"])):
        raise ValueError("Unexpected fresh test inventory")
    if training["grammar_validation"]["questions"]!=192:
        raise ValueError("Unexpected validation inventory")
    if any(1+len(tok.encode(quiz_prompt(r["qa"]["question"])))+16>model.config["block"] for r in rows):
        raise ValueError("Evaluation would truncate source")
    results=score(rows,lambda prompt:generate(model,tok,prompt,count=16,temperature=0))
    f=results["full_source"]
    report={"format":"aha-evidence-v2-experiment","mode":"demo","seed":seed,"steps":800,
            "corpus_id":meta["corpus_id"],"parameters":training["parameters"],
            "validation":training["grammar_validation"],**results,
            "proposed_targets_met":f["complete_contrast_pairs"]/f["contrast_pairs"]>=0.8 and
                f["missing_person_correct"]/f["missing_person_questions"]>=0.9 and
                f["missing_attribute_correct"]/f["missing_attribute_questions"]>=0.9 and
                results["no_source"]["unknown_answers"]/len(rows)>=0.9,
            "production_ready":False,
            "warning":"Fresh synthetic templates only. No direct improvement claim versus 4.8's different test."}
    with (out/"evidence-report.json").open("x",encoding="utf-8") as f:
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
