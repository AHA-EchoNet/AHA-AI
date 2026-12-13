"""Lexeme-disjoint semantic experiment; matched context and support controls."""
import argparse
import json
from pathlib import Path
import torch
from academy_scale_training import fit,diagnostic
from academy_extended_training import ContextEncoder
from academy_content_ranker import prompt
from academy_semantic_curriculum import pairs,audit,strip_support
from academy_scale_data import flatten
from aha_tokenizer import learn
from pilot_rights_registry import fingerprint

def run(steps=300,seed=42):
    if type(steps) is not int or not 1<=steps<=2000:
        raise ValueError("Invalid steps")
    torch.set_num_threads(2)
    inventory=audit()
    tr,va,te=(pairs(s) for s in ("train","validation","test"))
    # Shared tokenizer learns exclusively from training lexemes and supports.
    tok=learn([prompt(t,o) for t in flatten(tr) for o in t["options"]],512)
    torch.manual_seed(seed)
    initial=ContextEncoder(tok.vocab_size)
    before=diagnostic(initial,tok,te)
    arms={}
    for name,train,val,test,ablate in (
        ("support",tr,va,te,False),
        ("no_support",strip_support(tr),strip_support(va),strip_support(te),False),
        ("no_query",tr,va,te,True),
    ):
        model,log=fit(tok,train,val,steps,seed,ablate=ablate)
        result=diagnostic(model,tok,test,ablate=ablate)
        no_query=diagnostic(model,tok,test,ablate=True)
        no_support=diagnostic(model,tok,strip_support(test),ablate=ablate)
        if no_query["pairs"]["both_correct"]:
            raise RuntimeError("Query-free invariant violated")
        arms[name]=dict(**log,heldout=result,query_removed=no_query,
                        support_removed=no_support)
    return dict(format="aha-semantic-generalization-10.1",mode="synthetic-only",
                inventory=inventory,seed=seed,steps_per_arm=steps,
                test_sha256=fingerprint(flatten(te)),initial=before,arms=arms,
                independent_benchmark=False,authentic_training_started=False,
                dictionary_evidence_verified=False,production_ready=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=300)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    r=run(a.steps,a.seed)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(r,f,ensure_ascii=False,indent=2)
    brief={k:v for k,v in r.items() if k!="arms"}
    brief["arms"]={k:{n:v[n] for n in ("best_step","best_loss","initial_loss","heldout","query_removed","support_removed")}
                   for k,v in r["arms"].items()}
    print("AHA_SEMANTIC_GENERALIZATION "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
