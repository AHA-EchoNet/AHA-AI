"""Local, explicitly authorized authentic pilot. No public CI training."""
import argparse
import json
from pathlib import Path
import sys

from private_pilot_run import _run_verified
from pilot_authentic_gate import from_archives
from pilot_training_plan import config, PRESETS
from library_readiness import private_destination


def run(folder, package, registry, review, holdout, holdout_review, out, settings,
        *, confirm_private_training=False, stop_after=None, resume=None, resume_sha=None):
    if confirm_private_training is not True:
        raise ValueError("Explicit private training authorization required")
    out = private_destination(out)
    if out.exists() or not out.parent.is_dir():
        raise ValueError("New private run directory required")
    plan, metadata, files, binding = from_archives(
        folder, package, registry, review, holdout, holdout_review, settings)
    return _run_verified(out, settings, plan, metadata, files, handoff=binding,
                         stop_after=stop_after, resume=resume, resume_sha=resume_sha)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "package", "registry", "review", "holdout", "holdout_review", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--confirm-private-training", action="store_true", required=True)
    p.add_argument("--preset", choices=tuple(PRESETS), default="wide-long")
    p.add_argument("--steps", type=int, default=300)
    p.add_argument("--batch", type=int, default=4)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--vocab", type=int, default=512)
    p.add_argument("--interval", type=int, default=25)
    p.add_argument("--stop-after", type=int)
    p.add_argument("--resume", type=Path)
    p.add_argument("--resume-sha")
    a = p.parse_args()
    try:
        report = run(a.folder, a.package, a.registry, a.review, a.holdout, a.holdout_review,
                     a.out, config(a.preset, a.steps, a.batch, a.seed, a.vocab, a.interval),
                     confirm_private_training=a.confirm_private_training, stop_after=a.stop_after,
                     resume=a.resume, resume_sha=a.resume_sha)
        print("AHA_AUTHENTIC_RUN " + json.dumps({k:report[k] for k in
              ("mode","status","completed_steps","parameters","tokens_processed",
               "authentic_training_started","production_ready")}, sort_keys=True))
    except Exception as exc:
        print("Authentic pilot blocked: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
