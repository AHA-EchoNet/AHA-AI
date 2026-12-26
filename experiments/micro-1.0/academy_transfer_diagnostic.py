"""Evaluate the validation-selected research model on a new authored challenge."""
import argparse
import json
from pathlib import Path
import torch
from academy_optimization_diagnostic import run as optimize
from academy_extended_training import ContextEncoder
from academy_content_ranker import evaluate,compact
from academy_context_pair_training import pair_metrics
from academy_transfer_challenge import tasks,pairs,audit
from pilot_rights_registry import fingerprint

def diagnostic(model,tok):
    r=evaluate(model,tok,tasks())
    return dict(individual=r,pairs=pair_metrics(r,pairs()))

def run(steps=200):
    # Audit/fingerprint before the existing optimizer runs. The challenge is
    # not passed into optimization, tokenization, or checkpoint selection.
    inventory=audit()
    challenge_sha=fingerprint(tasks())
    optimization,model,tok=optimize(steps)
    torch.manual_seed(optimization["selection"]["seed"])
    initial=ContextEncoder(tok.vocab_size)
    before=diagnostic(initial,tok)
    after=diagnostic(model,tok)
    control=evaluate(model,tok,tasks(),ablate=True)
    control_pairs=pair_metrics(control,pairs())
    if control_pairs["both_correct"]:
        raise RuntimeError("Passage-free invariant violated")
    if fingerprint(tasks())!=challenge_sha:
        raise RuntimeError("Challenge changed")
    return dict(format="aha-transfer-diagnostic-9.9",mode="synthetic-only",
                challenge_sha256=challenge_sha,inventory=inventory,
                optimization=optimization,before=before,after=after,
                without_passage=dict(individual=control,pairs=control_pairs),
                selection=optimization["selection"],challenge_used_for_selection=False,
                independent_benchmark=False,authentic_training_started=False,
                production_ready=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--steps",type=int,default=200)
    a=p.parse_args()
    r=run(a.steps)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(r,f,ensure_ascii=False,indent=2)
    brief={k:v for k,v in r.items() if k not in ("optimization","before","after","without_passage")}
    for k in ("before","after","without_passage"):
        brief[k]=dict(individual=compact(r[k]["individual"]),pairs=r[k]["pairs"])
    print("AHA_TRANSFER_DIAGNOSTIC "+json.dumps(brief,sort_keys=True))

if __name__=="__main__":
    main()
