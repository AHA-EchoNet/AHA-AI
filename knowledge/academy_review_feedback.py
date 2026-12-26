"""11.3. Turn verified failures into follow-up checks, without changing evidence."""
from copy import deepcopy

from academy_hypothesis_review import analyze
from pilot_rights_registry import fingerprint


def _task(track, finding, rows):
    source, target = finding["claim"], track["claim"]
    if any(source[k] != target[k] for k in ("subject", "property")):
        return None
    same = source["scope"] == target["scope"]
    if same and finding["entry_id"] != track["entry_id"]:
        return None
    models = track["hypotheses"]
    if not same:
        # Never transfer a negative verdict. Retest only an active matching rule.
        match = next((h for h in models if h["id"] == finding["hypothesis"]), None)
        if not match:
            return None
        context = {k: finding["evidence"][0][k] for k in match["fields"]}
        replication = next((r for r in match["rules"] if r["when"] == context), None)
        if replication is None:
            return None
        return dict(action="test_transfer", priority=4,
                    hypotheses=[match["id"]], check=match["falsifier"],
                    replication=replication)
    pair = [rows[fingerprint(r["ref"])] for r in finding["evidence"]]
    missing = sorted(k for k in finding["missing"] if any(k not in r for r in pair))
    if missing:
        return dict(action="complete_context", priority=0,
                    fields=missing, check="Fyll inn manglende opplysninger for de angitte observasjonene.",
                    witnesses=[r["ref"] for r in pair if any(k not in r for k in missing)])
    changed = {k for k in ("origin", "period", "method") if pair[0][k] != pair[1][k]}
    alternatives = [h["id"] for h in models if changed.intersection(h["fields"])]
    proposal = track["next_observation"]
    if alternatives and proposal:
        predictions = proposal["predictions"]
        tested = sorted(set(alternatives) & set(predictions["support"] + predictions["challenge"]))
        if tested:
            return dict(action="compare_alternatives", priority=1,
                        hypotheses=tested, observation=proposal, check="Test de ulike forutsigelsene ved å endre ett forhold.")
    if alternatives:
        model = next(h for h in models if h["id"] in alternatives)
        return dict(action="replicate_alternative", priority=2,
                    hypotheses=[model["id"]], replication=model["rules"][0],
                    check=model["falsifier"])
    return dict(action="recheck_witnesses", priority=3,
                check="Gjenta observasjonene og kontroller kildene.",
                witnesses=[row["ref"] for row in finding["evidence"]])


def plan(history):
    review = analyze(history)
    tasks = {}
    if history:
        for track, saved in zip(history[-1]["report"]["tracks"], history[-1]["tracks"]):
            rows = {fingerprint(r["ref"]): r for r in saved["observations"]}
            for index, finding in enumerate(review["refutations"]):
                task = _task(track, finding, rows)
                if task is None:
                    continue
                task.update(entry_id=track["entry_id"], claim=track["claim"])
                key = fingerprint(task)
                if key not in tasks:
                    tasks[key] = dict(task, findings=[], triggers=set())
                tasks[key]["findings"].append(index)
                tasks[key]["triggers"].add(fingerprint(finding["trigger"]))
    for task in tasks.values():
        task["distinct_triggers"] = len(task.pop("triggers"))
    ordered = sorted(tasks.values(), key=lambda t: (t["priority"], -t["distinct_triggers"],
                                                     fingerprint(t)))
    result = dict(format="aha-review-feedback-11.3", head=review["head"],
                  through=history[-1]["through"] if history else 0,
                  review_sha256=review["receipt_sha256"], tasks=deepcopy(ordered),
                  exceptions=review["exceptions"], unresolved=review["unresolved"],
                  requires_review=True, canonical_write=False, training_approved=0,
                  automatic_collection=False)
    result["receipt_sha256"] = fingerprint(result)
    return result
