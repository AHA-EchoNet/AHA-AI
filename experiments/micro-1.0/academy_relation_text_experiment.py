"""Evaluate text-only parsing and a genuine neural candidate with a proof gate."""
import argparse
import json
from pathlib import Path
from collections import Counter
import torch
from academy_relation_curriculum import pairs,flatten,RULES,OPTIONS,question
from academy_relation_text_proof import solve,verify,gate
from academy_scale_training import fit
from academy_content_ranker import prompt,evaluate
from academy_context_pair_training import pair_metrics
from aha_tokenizer import learn
from pilot_rights_registry import fingerprint

def public_task(task):
    return {k:task[k] for k in ("id","kind","text","question","options","correct")}

def parser_report(ps):
    rows=[]
    for t in flatten(ps):
        r=solve(t["text"],t["question"],t["options"])
        if r["answer"] is not None:
            verify(t["text"],t["question"],t["options"],r)
        rows.append(dict(id=t["id"],answer=r["answer"],correct=r["answer"]==t["correct"],receipt=r))
    return dict(tasks=len(rows),correct=sum(r["correct"] for r in rows),
                proofs=sum(r["receipt"]["status"]=="entailed" for r in rows),
                abstained=sum(r["answer"] is None for r in rows),
                pairs=pair_metrics(dict(rows=rows),ps),rows=rows)

def challenge():
    q=RULES+" "+question(("subtype","nav","tel"))
    cases=[
        ("negation","nav er ikke en underkategori av tel.",q),
        ("conditional","Hvis nav er en underkategori av tel, gjelder regelen.",q),
        ("quoted",'"nav er en underkategori av tel."',q),
        ("trailing","nav er en underkategori av tel. Dette er usikkert.",q),
        ("incomplete","nav er en underkategori av tel",q),
        ("unscoped","nav er en underkategori av tel.","Er nav en underkategori av tel?"),
        ("reversed","Kategorien nav omfatter underkategorien tel.",q),
        ("direct","Kategorien tel omfatter underkategorien nav.",q),
    ]
    expected=[None,None,None,None,None,None,1,0]
    results=[]
    for (key,text,question_text),answer in zip(cases,expected):
        r=solve(text,question_text,OPTIONS)
        results.append(dict(id=key,expected=answer,answer=r["answer"],correct=r["answer"]==answer))
    return dict(tasks=len(results),correct=sum(r["correct"] for r in results),rows=results)

def run(steps=250):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    torch.set_num_threads(2)
    tr,va,te=(pairs(s) for s in ("train","validation","test"))
    parsed={s:parser_report(ps) for s,ps in (("train",tr),("validation",va),("test",te))}
    robustness=challenge()
    if robustness["correct"]!=robustness["tasks"]:
        raise RuntimeError("Controlled grammar robustness regression")
    tok=learn([prompt(public_task(t),o) for t in flatten(tr) for o in t["options"]],512)
    model,log=fit(tok,tr,va,steps,42)
    # The model receives only the same rendered strings as in 10.2.
    tasks=[public_task(t) for t in flatten(te)]
    predictions=evaluate(model,tok,tasks)
    by_id={r["id"]:r for r in predictions["rows"]}
    rows=[]
    for t in tasks:
        neural=by_id[t["id"]]["answer"]
        result=gate(t["text"],t["question"],t["options"],neural)
        rows.append(dict(id=t["id"],answer=result["answer"],correct=result["answer"]==t["correct"],
                         neural_answer=neural,status=result["status"],receipt=result["receipt"]))
    accepted=sum(r["answer"] is not None for r in rows)
    correct=sum(r["correct"] for r in rows)
    return dict(format="aha-neurosymbolic-probe-10.3",mode="synthetic-only",
                parser=parsed,robustness=robustness,training=log,
                neural=predictions,gate=dict(tasks=len(rows),accepted=accepted,correct=correct,
                    abstained=len(rows)-accepted,dispositions=dict(Counter(r["status"] for r in rows)),
                    pairs=pair_metrics(dict(rows=rows),te),rows=rows),
                heldout_sha256=fingerprint(tasks),
                controlled_grammar_only=True,independent_benchmark=False,
                authentic_training_started=False,canonical_graph_updated=False,production_ready=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=250)
    a=p.parse_args()
    r=run(a.steps)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(r,f,ensure_ascii=False,indent=2)
    brief={k:v for k,v in r.items() if k not in ("parser","neural","gate")}
    brief["parser"]={s:{k:v for k,v in x.items() if k!="rows"} for s,x in r["parser"].items()}
    brief["neural"]={k:v for k,v in r["neural"].items() if k!="rows"}
    brief["gate"]={k:v for k,v in r["gate"].items() if k!="rows"}
    print("AHA_TEXT_PROOF "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
