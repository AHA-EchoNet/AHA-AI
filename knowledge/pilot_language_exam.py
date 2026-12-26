"""Private, human-authored reading and language diagnostic tasks.

All tasks reference individually approved held-out texts. No automatic
generation or linguistic correctness claim. The task file must be frozen
before examining the selected model. Public CI uses fictional fixtures only.
"""
from collections import Counter
from datetime import date
import unicodedata

from pilot_rights_registry import fingerprint, parse_date

DIMENSIONS = ("vocabulary", "grammar", "syntax", "reference", "context", "meaning")
MIN_PER_DIMENSION = 3
MAX_TASKS = 300


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def validate_tasks(document, rows, handoff, *, today=None):
    today = today or date.today()
    if (set(document) != {"format", "holdout_plan_sha256", "holdout_review_sha256", "tasks"}
            or document["format"] != "aha-private-language-exam-v1"
            or any(document[k] != handoff[k] for k in ("holdout_plan_sha256", "holdout_review_sha256"))):
        raise ValueError("Task evidence binding mismatch")
    by_id = {r["id"]:r for r in rows}
    if len(by_id) != len(rows):
        raise ValueError("Duplicate holdout row")
    tasks = document["tasks"]
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= MAX_TASKS:
        raise ValueError("Invalid task count")
    ids, signatures = set(), set()
    counts = Counter()
    groups = {d:set() for d in DIMENSIONS}
    required = {"id","holdout_id","dimension","question","options","correct",
                "evidence_quote","rationale","reviewer","reviewed_on","reviewed"}
    for task in tasks:
        if set(task) != required:
            raise ValueError("Unexpected task fields")
        for k in ("id","holdout_id","question","evidence_quote","rationale","reviewer","reviewed_on"):
            if not isinstance(task[k], str) or not task[k].strip():
                raise ValueError("Missing task field")
        if task["id"] in ids or task["dimension"] not in DIMENSIONS:
            raise ValueError("Duplicate task or unknown dimension")
        row = by_id.get(task["holdout_id"])
        if row is None or task["evidence_quote"] not in row["text"]:
            raise ValueError("Task lacks exact approved evidence")
        if task["reviewed"] is not True or parse_date(task["reviewed_on"]) > today:
            raise ValueError("Task review missing or future dated")
        options = task["options"]
        if (not isinstance(options, list) or len(options) != 2
                or any(not isinstance(x,str) or not x.strip() or len(x)>240 for x in options)
                or normalized(options[0]) == normalized(options[1])
                or type(task["correct"]) is not int or task["correct"] not in (0,1)
                or len(task["question"]) > 300):
            raise ValueError("Invalid binary task")
        signature = (task["holdout_id"], normalized(task["question"]),
                     tuple(sorted(normalized(x) for x in options)))
        if signature in signatures:
            raise ValueError("Repeated question and option pair")
        ids.add(task["id"])
        signatures.add(signature)
        counts[task["dimension"]] += 1
        groups[task["dimension"]].add((row["source"], row["group"]))
    blockers = [d for d in DIMENSIONS if counts[d] < MIN_PER_DIMENSION or len(groups[d]) < 2]
    return dict(task_sha256=fingerprint(document), tasks=len(tasks),
                dimensions={d:counts[d] for d in DIMENSIONS},
                dimension_groups={d:len(groups[d]) for d in DIMENSIONS},
                blocked_dimensions=blockers, thresholds_met=not blockers,
                linguistic_validity_independently_verified=False)


def summarize(tasks, baseline, candidate):
    """Every question contributes one vote; ties and order sensitivity abstain."""
    ids = {t["id"] for t in tasks}
    if len(ids) != len(tasks) or set(baseline) != ids or set(candidate) != ids:
        raise ValueError("Diagnostic inventory mismatch")
    for predictions in (baseline,candidate):
        if any(v is not None and (type(v) is not int or v not in (0,1)) for v in predictions.values()):
            raise ValueError("Invalid diagnostic prediction")
    def aggregate(subset):
        n = len(subset)
        before = sum(baseline[t["id"]] == t["correct"] for t in subset)
        after = sum(candidate[t["id"]] == t["correct"] for t in subset)
        return dict(tasks=n, baseline_correct=before, candidate_correct=after,
                    baseline_abstained=sum(baseline[t["id"]] is None for t in subset),
                    candidate_abstained=sum(candidate[t["id"]] is None for t in subset),
                    baseline_accuracy=before/n if n else None,
                    candidate_accuracy=after/n if n else None,
                    delta_accuracy=(after-before)/n if n else None)
    return dict(overall=aggregate(tasks),
                dimensions={d:aggregate([t for t in tasks if t["dimension"]==d]) for d in DIMENSIONS},
                general_language_understanding_verified=False, production_ready=False)
