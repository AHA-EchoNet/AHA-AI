"""Private diagnostic, separate from final predictive-loss exam and training."""
import argparse
import json
import math
from pathlib import Path
import sys

import torch
from aha_tokenizer import BOS
from authentic_pilot_exam import verified_models, read_local
from pilot_authentic_gate import evaluation_from_archives
from pilot_language_exam import validate_tasks, summarize
from pilot_rights_registry import fingerprint
from library_readiness import private_destination
from literature_intake import write_private


def prompts(text, task):
    for order in ((0,1),(1,0)):
        a,b = (task["options"][i] for i in order)
        yield order, f"Tekst: {text}\nSpørsmål: {task['question']}\nA: {a}\nB: {b}\nSvar:"


@torch.no_grad()
def predict(model, tok, text, task):
    """Require same semantic choice in both option orders; never truncate."""
    labels = [tok.encode(x) for x in ("A","B")]
    if any(len(x) != 1 for x in labels) or labels[0] == labels[1]:
        raise ValueError("Expected distinct single-token choice labels")
    answers = []
    model.eval()
    for order, prompt in prompts(text, task):
        ids = [BOS] + tok.encode(prompt)
        if len(ids) > model.config["block"]:
            return None, "context_overflow"
        logits = model(torch.tensor([ids],dtype=torch.long))[0,-1]
        a,b = (float(logits[label[0]]) for label in labels)
        if not math.isfinite(a) or not math.isfinite(b):
            raise ValueError("Nonfinite diagnostic score")
        if abs(a-b) <= 1e-7:
            return None, "tie"
        answers.append(order[0 if a>b else 1])
    return (answers[0], None) if answers[0] == answers[1] else (None, "order_sensitive")


def diagnostic(root, checkpoint_sha, handoff, rows, document, task_sha):
    if fingerprint(document) != task_sha:
        raise ValueError("Frozen task digest mismatch")
    validated = validate_tasks(document, rows, handoff[3])
    if not validated["thresholds_met"]:
        raise ValueError("Language diagnostic coverage below minimum")
    baseline, candidate, tok, step = verified_models(root, checkpoint_sha, handoff)
    by_id = {r["id"]:r for r in rows}
    tasks = document["tasks"]
    predictions = [{},{}]
    reasons = [{},{}]
    from collections import Counter
    for i,model in enumerate((baseline,candidate)):
        counts = Counter()
        for task in tasks:
            value, reason = predict(model,tok,by_id[task["holdout_id"]]["text"],task)
            predictions[i][task["id"]] = value
            if reason:
                counts[reason] += 1
        reasons[i] = dict(counts)
    result = summarize(tasks,*predictions)
    result.update(format="aha-private-language-diagnostic-v1",
                  task_sha256=task_sha, checkpoint_sha256=checkpoint_sha,
                  selected_validation_step=step, baseline_abstention_reasons=reasons[0],
                  candidate_abstention_reasons=reasons[1],
                  task_coverage=validated["dimensions"],
                  context_policy="no-truncation", selection="validation-only",
                  linguistic_validity_independently_verified=False)
    return result


def run(folder, package, registry, review, holdout, holdout_review, root, tasks, out,
        *, checkpoint_sha, task_sha, confirm_final_diagnostic=False):
    if confirm_final_diagnostic is not True:
        raise ValueError("Explicit final diagnostic confirmation required")
    out = private_destination(out)
    settings = json.loads(read_local(root / "plan.json"))["configuration"]
    handoff, rows = evaluation_from_archives(folder, package, registry, review,
                                            holdout, holdout_review, settings)
    document = json.loads(read_local(tasks))
    result = diagnostic(root, checkpoint_sha, handoff, rows, document, task_sha)
    write_private(out,json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder","package","registry","review","holdout","holdout_review","root","tasks","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--checkpoint-sha",required=True)
    p.add_argument("--task-sha",required=True)
    p.add_argument("--confirm-final-diagnostic",action="store_true",required=True)
    a=p.parse_args()
    try:
        result=run(a.folder,a.package,a.registry,a.review,a.holdout,a.holdout_review,a.root,a.tasks,a.out,
                   checkpoint_sha=a.checkpoint_sha,task_sha=a.task_sha,
                   confirm_final_diagnostic=a.confirm_final_diagnostic)
        print("AHA_LANGUAGE_DIAGNOSTIC "+json.dumps(dict(tasks=result["overall"]["tasks"],
                production_ready=False),sort_keys=True))
    except Exception as exc:
        print("Language diagnostic blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
