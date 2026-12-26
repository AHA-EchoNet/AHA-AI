"""Train a neural candidate ranker on relation text; compare with explicit rule baseline."""
import argparse
import json
from pathlib import Path
import torch
from academy_scale_training import fit,diagnostic
from academy_extended_training import ContextEncoder
from academy_content_ranker import prompt
from academy_relation_curriculum import pairs,flatten,audit,symbolic
from academy_context_pair_training import pair_metrics
from aha_tokenizer import learn
from pilot_rights_registry import fingerprint

def rule_report(ps):
    rows=[]
    for t in flatten(ps):
        r=symbolic(t)
        rows.append(dict(id=t["id"],answer=r["answer"],correct=r["answer"]==t["correct"],
                         evidence_indices=r["evidence_indices"],status=r["status"]))
    return dict(correct=sum(r["correct"] for r in rows),tasks=len(rows),
                pairs=pair_metrics(dict(rows=rows),ps),rows=rows,
                structured_premises_supplied=True,neural=False)

def run(steps=250):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    torch.set_num_threads(2)
    inventory=audit()
    tr,va,te=(pairs(s) for s in ("train","validation","test"))
    # Neural ranker sees text, question and option only; facts/query metadata
    # are available exclusively to the symbolic reference.
    tok=learn([prompt(t,o) for t in flatten(tr) for o in t["options"]],512)
    runs=[]
    for seed in (42,43):
        torch.manual_seed(seed)
        initial=ContextEncoder(tok.vocab_size)
        row=dict(seed=seed,initial=diagnostic(initial,tok,te),arms={})
        for name,ablate in (("full",False),("no_premises",True)):
            model,log=fit(tok,tr,va,steps,seed,ablate=ablate)
            result=diagnostic(model,tok,te,ablate=ablate)
            omitted=diagnostic(model,tok,te,ablate=True)
            if omitted["pairs"]["both_correct"]:
                raise RuntimeError("Premise omission invariant violated")
            row["arms"][name]=dict(**log,heldout=result,without_premises=omitted)
        runs.append(row)
    return dict(format="aha-relation-generalization-10.2",mode="synthetic-only",
                inventory=inventory,steps_per_arm=steps,heldout_sha256=fingerprint(flatten(te)),
                runs=runs,rule_reference=rule_report(te),
                independent_benchmark=False,authentic_training_started=False,
                canonical_graph_updated=False,production_ready=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=250)
    a=p.parse_args()
    r=run(a.steps)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(r,f,ensure_ascii=False,indent=2)
    brief={k:v for k,v in r.items() if k!="rule_reference"}
    brief["rule_reference"]={k:v for k,v in r["rule_reference"].items() if k!="rows"}
    print("AHA_RELATION_GENERALIZATION "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
