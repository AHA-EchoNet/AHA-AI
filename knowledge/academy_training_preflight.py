"""Readiness check using the same authentic archive gate as the private trainer."""
import argparse
import json
from pathlib import Path
import sys
from pilot_authentic_gate import from_archives
from pilot_training_plan import config


def check(folder,package,registry,review,holdout,holdout_review,settings):
    plan,tokenizer,files,binding=from_archives(folder,package,registry,review,holdout,holdout_review,settings)
    if (not plan["pilot_data_thresholds_met"] or tokenizer is None
            or set(files)!={"train.jsonl","validation.jsonl"}
            or binding["recorded_attestations_checked"] is not True
            or plan["training_started"] is not False
            or binding["production_ready"] is not False):
        raise ValueError("Unexpected training gate output")
    counts={split:{k:plan["splits"][split][k] for k in ("records","groups","target_tokens","windows")}
            for split in ("train","validation")}
    return dict(format="aha-academy-training-preflight-v1",
                recorded_requirements_met=True,splits=counts,
                evaluation_records=binding["evaluation_records"],
                evaluation_groups=binding["evaluation_groups"],
                tokenizer_prepared_in_memory=True,model_training_started=False,
                independent_verification=False,training_authorized=False,
                production_ready=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("folder","package","registry","review","holdout","holdout_review"):
        p.add_argument(name,type=Path)
    p.add_argument("--confirm-local-evidence-check",action="store_true",required=True)
    a=p.parse_args()
    try:
        result=check(a.folder,a.package,a.registry,a.review,a.holdout,a.holdout_review,config())
        print("AHA_TRAINING_PREFLIGHT "+json.dumps(result,sort_keys=True))
    except Exception as exc:
        print("AHA training preflight blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
