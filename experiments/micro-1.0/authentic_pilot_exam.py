"""Final private paired exam of a completed authentic pilot; never selects models."""
import argparse
import io
import json
import math
from pathlib import Path
import sys

import torch
from train import Micro, windows, evaluate
from aha_tokenizer import Tokenizer
from private_pilot_run import VERSION, sha, json_bytes
from pilot_training_plan import tokenizer_payload
from pilot_authentic_gate import evaluation_from_archives
from pilot_holdout import paired_losses
from literature_intake import write_private
from library_readiness import private_destination


def read_local(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected local regular file")
    return path.read_bytes()


def verified_models(root, checkpoint_sha, handoff):
    """Pin final checkpoint, evidence, tokenizer and exact validation selection."""
    plan, metadata, files, evidence = handoff
    settings = plan["configuration"]
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected local run directory")
    report = json.loads(read_local(root / "report.json"))
    if (report["mode"] != "authentic-private-pilot" or report["status"] != "complete"
            or report["completed_steps"] != settings["steps"]
            or report["planned_steps"] != settings["steps"]
            or report["configuration"] != settings
            or report["checkpoint_sha256"] != checkpoint_sha):
        raise ValueError("Completed pinned authentic run required")
    name = f"checkpoint-{settings['steps']:04d}.pt"
    if report["checkpoint"] != name:
        raise ValueError("Unexpected final checkpoint name")
    if (read_local(root / "plan.json") != json_bytes(plan)
            or read_local(root / "tokenizer.json") != tokenizer_payload(metadata).encode()
            or read_local(root / "handoff.json") != json_bytes(evidence)):
        raise ValueError("Run evidence mismatch")
    raw = read_local(root / name)
    if sha(raw) != checkpoint_sha:
        raise ValueError("Checkpoint digest mismatch")
    binding = dict(version=VERSION, mode="authentic-private-pilot",
                   plan_sha256=sha(json_bytes(plan)),
                   tokenizer_sha256=sha(tokenizer_payload(metadata).encode()),
                   torch_version=str(torch.__version__), device="cpu", threads=2,
                   handoff_sha256=sha(json_bytes(evidence)))
    if report["binding"] != binding:
        raise ValueError("Run binding mismatch")
    ck = torch.load(io.BytesIO(raw), map_location="cpu", weights_only=True)
    if ck["binding"] != binding or ck["step"] != settings["steps"]:
        raise ValueError("Checkpoint binding mismatch")
    history = ck["history"]
    expected_steps = [0] + [i for i in range(1, settings["steps"] + 1)
                         if i % settings["validation_interval"] == 0 or i == settings["steps"]]
    if (history != report["history"] or [r["step"] for r in history] != expected_steps
            or any(not math.isfinite(r["validation_loss"]) or r["validation_loss"] < 0 for r in history)):
        raise ValueError("Invalid validation history")
    best = min(history, key=lambda r:r["validation_loss"])
    if (best["step"] != ck["best_step"] or best["validation_loss"] != ck["best_loss"]
            or best["step"] != report["best_validation_step"]
            or best["validation_loss"] != report["best_validation_loss"]):
        raise ValueError("Checkpoint not selected by validation")
    tok = Tokenizer(metadata["merges"])
    torch.set_num_threads(2)
    torch.manual_seed(settings["seed"])
    baseline = Micro(tok.vocab_size, **settings["architecture"])
    candidate = Micro(tok.vocab_size, **settings["architecture"])
    if ck["config"] != baseline.config:
        raise ValueError("Model architecture mismatch")
    candidate.load_state_dict(ck["best_model"], strict=True)
    # Verify selected weights and baseline reproduce the recorded validation loss.
    val = windows((json.loads(line)["text"] for line in files["validation.jsonl"].splitlines()),
                  tok, settings["architecture"]["block"])
    for model, recorded in ((baseline, history[0]["validation_loss"]),
                            (candidate, best["validation_loss"])):
        value, count = evaluate(model, val, settings["batch_size"])
        if count != report["validation_tokens"] or not math.isclose(value, recorded, rel_tol=1e-7, abs_tol=1e-7):
            raise ValueError("Validation replay mismatch")
    return baseline, candidate, tok, best["step"]


def score(model, rows, tok, block, batch_size):
    result = []
    for row in rows:
        loss, tokens = evaluate(model, windows([row["text"]], tok, block), batch_size)
        if tokens != len(tok.encode(row["text"])) + 1:
            raise ValueError("Exam target count mismatch")
        result.append(dict(id=row["id"], tokens=tokens, nll_sum=loss*tokens))
    return result


def exam(root, checkpoint_sha, handoff, rows):
    if len(rows) != handoff[3]["evaluation_records"] or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Evaluation inventory mismatch")
    baseline, candidate, tok, best_step = verified_models(root, checkpoint_sha, handoff)
    settings = handoff[0]["configuration"]
    args = (rows, tok, settings["architecture"]["block"], settings["batch_size"])
    before, after = score(baseline, *args), score(candidate, *args)
    ids = [r["id"] for r in rows]
    overall = paired_losses(ids, before, after)
    by_source = {}
    for source in sorted({r["source"] for r in rows}):
        subset = {r["id"] for r in rows if r["source"] == source}
        by_source[source] = paired_losses(sorted(subset),
            [r for r in before if r["id"] in subset], [r for r in after if r["id"] in subset])
    return dict(format="aha-private-final-exam-v1", checkpoint_sha256=checkpoint_sha,
                evidence_sha256=sha(json_bytes(handoff[3])), selected_validation_step=best_step,
                overall=overall, by_source=by_source, selection="validation-only",
                baseline="same-seed-untrained-model-train-only-tokenizer",
                execution_completed=True, independent_verification=False,
                general_language_understanding_verified=False, production_ready=False)


def run(folder, package, registry, review, holdout, holdout_review, root, out,
        *, checkpoint_sha, confirm_final_exam=False):
    if confirm_final_exam is not True:
        raise ValueError("Explicit final examination confirmation required")
    out = private_destination(out)
    if out.exists() or not out.parent.is_dir():
        raise ValueError("New private examination output required")
    root = Path(root)
    settings = json.loads(read_local(root / "plan.json"))["configuration"]
    handoff, rows = evaluation_from_archives(folder, package, registry, review,
                                            holdout, holdout_review, settings)
    result = exam(root, checkpoint_sha, handoff, rows)
    write_private(out, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "package", "registry", "review", "holdout", "holdout_review", "root", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--checkpoint-sha", required=True)
    p.add_argument("--confirm-final-exam", action="store_true", required=True)
    a = p.parse_args()
    try:
        result = run(a.folder, a.package, a.registry, a.review, a.holdout, a.holdout_review,
                     a.root, a.out, checkpoint_sha=a.checkpoint_sha,
                     confirm_final_exam=a.confirm_final_exam)
        print("AHA_FINAL_EXAM " + json.dumps(dict(records=result["overall"]["records"],
              execution_completed=True, production_ready=False), sort_keys=True))
    except Exception as exc:
        print("Final examination blocked: " + type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
