"""Summarize a historical, manually collected alpha test record.

This is deliberately not an attestation verifier or a release authorization.
Changing a JSON file cannot authorize deployment.
"""
import argparse
import json
from pathlib import Path
from statistics import mean

PRESETS={"scale-base":891648,"scale-large":3356160}
SEEDS={42,43}
SUITES={"knowledge":155,"micro":95,"insight":29,"local_browser":6}
LIMITATIONS={"reviewed_production_corpus_missing","independent_real_world_exam_missing",
             "human_insight_usefulness_review_missing","insight_reasoning_not_in_live_chat",
             "physical_ipad_test_missing","publication_approval_missing"}


def count(value,maximum):
    if type(value) is not int or not 0<=value<=maximum:
        raise ValueError("Invalid count")
    return value


def summarize(data):
    if data.get("format")!="aha-alpha-quality-review-v1":
        raise ValueError("Unsupported snapshot")
    e=data["evidence"]
    suites={}
    for name,expected in SUITES.items():
        v=e[name]
        if v["total"]!=expected:
            raise ValueError("Unexpected suite inventory")
        suites[name]=count(v["passed"],expected)==expected
    if type(e["static_browser"]["passed"]) is not bool:
        raise ValueError("Invalid static browser status")
    suites["static_browser"]=e["static_browser"]["passed"]
    arms=e["scaling"]["arms"]
    if len(arms)!=4 or {(a["preset"],a["seed"]) for a in arms}!={(p,s) for p in PRESETS for s in SEEDS}:
        raise ValueError("All fixed scaling arms required")
    for a in arms:
        if a["parameters"]!=PRESETS[a["preset"]] or a["questions"]!=180:
            raise ValueError("Wrong model or test inventory")
        count(a["test_correct"],180)
        count(a["validation_correct"],180)
        if type(a["supervised_tokens"]) is not int or a["supervised_tokens"]<=0:
            raise ValueError("Invalid token count")
    for seed in SEEDS:
        if len({a["supervised_tokens"] for a in arms if a["seed"]==seed})!=1:
            raise ValueError("Unequal token budgets")
    rates={p:mean(a["test_correct"]/180 for a in arms if a["preset"]==p) for p in PRESETS}
    domain=e["domain"]["arms"]
    if len(domain)!=2 or {a["seed"] for a in domain}!=SEEDS:
        raise ValueError("Both domain seeds required")
    for a in domain:
        if (a["questions"],a["answerable_questions"],a["unknown_questions"],a["contrast_pairs"])!=(72,48,24,24):
            raise ValueError("Unexpected domain test inventory")
        for k,n in (("full_correct",72),("no_source_correct",72),("answerable_correct",48),
                    ("unknown_correct",24),("complete_pairs",24)):
            count(a[k],n)
        if a["full_correct"]!=a["answerable_correct"]+a["unknown_correct"] or 2*a["complete_pairs"]>a["answerable_correct"]:
            raise ValueError("Inconsistent domain scores")
    if set(data["limitations"])!=LIMITATIONS:
        raise ValueError("Historical snapshot limitations cannot be removed")
    blockers=sorted(LIMITATIONS)
    # Proposed minimums for a future synthetic readiness experiment, not
    # independently calibrated acceptance thresholds for real users.
    # Each seed must satisfy them; averages hide unstable behavior.
    thresholds={"mixed_language_test_rate":0.8,"domain_complete_pair_rate":0.8,
                "domain_unknown_rate":0.9}
    if not any(all(a["test_correct"]/180>=0.8 for a in arms if a["preset"]==p) for p in PRESETS):
        blockers.append("synthetic_language_target_not_met")
    if any(a["complete_pairs"]/24<0.8 for a in domain):
        blockers.append("synthetic_contrast_target_not_met")
    if any(a["unknown_correct"]/24<0.9 for a in domain):
        blockers.append("synthetic_abstention_target_not_met")
    if not all(suites.values()):
        blockers.append("technical_suite_failure")
    return {"format":"aha-alpha-quality-summary-v1","evidence_type":"historical_manual_snapshot",
            "reviewed_revision":data["reviewed_revision"],"technical_suites":suites,
            "technical_snapshot_green":all(suites.values()),"scaling_mean_test_rates":rates,
            "larger_model_improved":rates["scale-large"]>rates["scale-base"],
            "domain_complete_pairs":[a["complete_pairs"] for a in domain],
            "domain_unknown_correct":[a["unknown_correct"] for a in domain],
            "proposed_synthetic_targets":thresholds,
            "status":"alpha_only","blockers":blockers,
            "production_ready":False,"deployment_authorized":False,
            "warning":"This report checks recorded counts, not authenticity of CI logs or human approval."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--require-production",action="store_true")
    a=p.parse_args()
    print(json.dumps(summarize(json.loads(a.snapshot.read_text(encoding="utf-8"))),indent=2))
    if a.require_production:
        raise SystemExit(1)
