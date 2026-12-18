"""Synthetic-only Micro inference through Academy 9.1, plus frozen authored exam."""
import argparse
from collections import Counter
from itertools import permutations
import hashlib
import json
import math
from pathlib import Path

import torch
from generate import open_model, generate
from aha_tokenizer import BOS, checked_trainer_rows
import academy_semantic_contrast as semantic
import academy_dialectical_exam as dialectical
import academy_synthesis as synthesis
import academy_integrated_learning as integrated
import academy_event_learning as events
from academy_insight_evaluation import evaluate
from pilot_rights_registry import fingerprint
import test_academy_concept_dialectical as fixtures

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def exam_tasks():
    rows=[]
    for p in semantic.build()["prompts"]:
        question={
            "context_synonym":"Hvilket alternativ er et synonym i denne sammenhengen?",
            "context_antonym":"Hvilket alternativ er en motsetning i denne sammenhengen?",
        }.get(p["relation"], "Hvilket alternativ beskriver betydningen av ordet "+p["target"]+" i sammenhengen?")
        rows.append(dict(id="sem:"+p["id"],text=p["text"],question=question,
                         overlap_checks=[p["text"]],
                         options=p["options"],correct=semantic.build()["answer_key"][p["id"]]["correct_index"]))
    for p in dialectical.build()["prompts"]:
        rows.append(dict(id="dial:"+p["id"],text="Tidligere: "+p["prior"]+"\nNy: "+p["incoming"],
                         question="Hvilken vurdering passer best?",options=p["options"],
                         overlap_checks=[p["prior"],p["incoming"]],
                         correct=dialectical.build()["answer_key"][p["id"]]["correct_index"]))
    return rows

@torch.no_grad()
def choice(model,tok,task):
    labels="ABC"[:len(task["options"])]
    label_ids=[tok.encode(x) for x in labels]
    if any(len(x)!=1 for x in label_ids):
        raise ValueError("Expected single-token labels")
    answers=[]
    for order in permutations(range(len(labels))):
        prompt=task["text"]+"\n"+task["question"]+"\n"+"\n".join(
            f"{label}: {task['options'][idx]}" for label,idx in zip(labels,order))+"\nSvar:"
        ids=[BOS]+tok.encode(prompt)
        if len(ids)>model.config["block"]:
            return dict(status="context_overflow",choices=answers,answer=None)
        logits=model(torch.tensor([ids],dtype=torch.long))[0,-1]
        scores=[float(logits[x[0]]) for x in label_ids]
        if not all(math.isfinite(x) for x in scores):
            raise ValueError("Nonfinite scores")
        ranking=sorted(range(len(scores)),key=lambda i:-scores[i])
        if scores[ranking[0]]-scores[ranking[1]]<=1e-7:
            return dict(status="tie",choices=answers,answer=None)
        answers.append(order[ranking[0]])
    answer=answers[0] if len(set(answers))==1 else None
    return dict(status="consistent" if answer is not None else "order_sensitive",
                choices=answers,answer=answer)

def score(model,tok,tasks):
    rows=[]
    for task in tasks:
        r=choice(model,tok,task)
        rows.append(dict(id=task["id"],correct=r["answer"]==task["correct"],
                         first_order_correct=bool(r["choices"] and r["choices"][0]==task["correct"]),**r))
    return dict(tasks=len(rows),correct=sum(r["correct"] for r in rows),
                first_order_correct=sum(r["first_order_correct"] for r in rows),
                statuses=dict(sorted(Counter(r["status"] for r in rows).items())),
                rows=rows)

def synthetic_session():
    f=fixtures.ConceptDialecticalTests()
    f.setUp()
    f.revision()
    f.row["ratings"]["source_fidelity"]=2
    state=integrated.empty()
    e=events.event("prior","text",f.text)
    state=integrated.receive(state,e,expected_sha256=fingerprint(state))
    s=integrated.session(state,e["id"],f.sheet)
    state=integrated.commit_review(state,e["id"],f.sheet,f.decisions,expected_session_sha256=fingerprint(s))
    return state,f.sheet

def drafts(model,tok):
    state,sheet=synthetic_session()
    results=[]
    for i,text in enumerate(("Dannelse og kunnskap kan henge sammen.","Plikt kan handle om ansvar.",
                             "Ære kan ha ulike betydninger.")):
        e=events.event("probe-"+str(i),"reflection",text)
        state=integrated.receive(state,e,expected_sha256=fingerprint(state))
        base=synthesis.propose(state,e["id"],sheet)
        samples=[]
        def adapter(c):
            # Only the synthesis field comes from neural generation; all other
            # fields remain explicitly rule-based scaffolding.
            d=synthesis.baseline(c)
            prompt="Tidligere: "+" | ".join(p["text"] for p in c["priors"])+"\nNy tekst: "+c["incoming"]["text"]+"\nMulig innsikt:"
            if 1+len(tok.encode(prompt))+32>model.config["block"]:
                raise ValueError("Context overflow")
            sample=generate(model,tok,prompt,count=32,temperature=0)
            samples.append(sample)
            text=sample["continuation"]
            if not sample["valid_utf8"] or not text.strip():
                raise ValueError("Invalid continuation")
            d["synthesis"]=text
            return d
        try:
            candidate=synthesis.propose(state,e["id"],sheet,generator=adapter,allow_model=True)
            report=evaluate(state,e["id"],sheet,[base,candidate])
            result=dict(status="structurally_accepted_unverified",comparison=report,
                        neural_field="synthesis",other_fields="rule_based",candidate=candidate)
        except ValueError as exc:
            result=dict(status="rejected",reason=str(exc))
        results.append(dict(event_id=e["id"],sample=samples[0] if samples else None,
                            baseline=base,**result))
    return results

def run(corpus,checkpoint,tokenizer,training_report):
    info=json.loads(Path(training_report).read_text())
    if info["best_checkpoint_sha256"]!=sha(checkpoint) or info["tokenizer_sha256"]!=sha(tokenizer):
        raise ValueError("Training report mismatch")
    model,tok,meta=open_model(checkpoint,tokenizer)
    if meta["mode"]!="demo" or info["mode"]!="demo":
        raise ValueError("Synthetic-only experiment")
    corpus_id,mode,tr,_=checked_trainer_rows(corpus,"train")
    _,_,va,_=checked_trainer_rows(corpus,"validation")
    if corpus_id!=meta["corpus_id"] or mode!="demo":
        raise ValueError("Corpus mismatch")
    tasks=exam_tasks()
    texts=[r["text"].casefold() for r in tr+va]
    if any(part.casefold() in txt for t in tasks for part in t["overlap_checks"] for txt in texts):
        raise ValueError("Exact exam passage overlap")
    torch.manual_seed(info["seed"])
    from train import Micro
    baseline=Micro(**model.config).eval()
    untrained=score(baseline,tok,tasks)
    trained=score(model,tok,tasks)
    generated=drafts(model,tok)
    return dict(format="aha-micro-synthesis-probe-v1",mode="synthetic-only",
                checkpoint_sha256=sha(checkpoint),exam_sha256=fingerprint(tasks),
                training_steps=info["steps"],parameters=info["parameters"],
                exact_exam_passage_overlap=0,blind_benchmark=False,
                untrained=untrained,trained=trained,drafts=generated,
                neural_generation_calls=sum(r["sample"] is not None for r in generated),
                accepted_drafts=sum(r["status"]=="structurally_accepted_unverified" for r in generated),
                authentic_training_started=False,truth_verified=False,canonical_write=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("corpus","checkpoint","tokenizer","training_report","out"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    torch.set_num_threads(2)
    r=run(a.corpus,a.checkpoint,a.tokenizer,a.training_report)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(r,f,ensure_ascii=False,indent=2)
    summary={k:r[k] for k in ("mode","training_steps","parameters","neural_generation_calls","accepted_drafts","exact_exam_passage_overlap")}
    for k in ("trained","untrained"):
        summary[k]={x:y for x,y in r[k].items() if x!="rows"}
    print("AHA_SYNTHESIS_PROBE "+json.dumps(summary,sort_keys=True))

if __name__=="__main__":
    main()
