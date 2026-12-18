"""11.2. Retrospective diagnostics for previously proposed deterministic rules."""
from collections import defaultdict

from academy_review_explanations import FACTORS
from pilot_rights_registry import fingerprint


def _diagnose(track, state, rows, sequence):
    reason = state["reason"]
    pair = [rows[fingerprint(reason[k])] for k in ("first", "second")]
    rule = next((r for r in state["hypothesis"]["rules"] if r["when"] == reason["context"]), None)
    contrary = (next(r for r in pair if r["polarity"] != rule["predicts"]) if rule else None)
    trigger = contrary or pair[1]
    missing = [k for k in FACTORS if any(k not in r for r in pair)]
    differing = [k for k in FACTORS if k not in missing and pair[0][k] != pair[1][k]]
    if missing:
        pattern = "missing_context"
        advice = "Registrer " + " og ".join(FACTORS[k][0] for k in missing) + " før ny sammenligning."
    elif differing:
        pattern = "other_factors_differ"
        advice = "Varier ett forhold om gangen og hold de øvrige registrerte forholdene like."
    else:
        pattern = "same_recorded_context"
        advice = "Gjenta observasjonen og kontroller målefeil og forhold som ikke er registrert."
    return dict(sequence=sequence, entry_id=track["entry_id"], claim=track["claim"],
                hypothesis=state["id"], previous_status=state["previous_status"],
                evidence=pair, trigger=trigger["ref"],
                trigger_type="new_observation" if trigger["ref"] in state["new_observations"]
                             else "completed_context",
                prior_rule=rule, prediction_failed=rule is not None,
                pattern=pattern, missing=missing, differing=differing, next_check=advice)


def _recommend(findings):
    suggestions = []
    for name in sorted({f["hypothesis"] for f in findings}):
        indexes = [i for i, f in enumerate(findings) if f["hypothesis"] == name]
        cases = [findings[i] for i in indexes]
        fields = name.split("+")
        compare = sorted({k for f in cases for k in f["differing"]})
        collect = sorted({k for f in cases for k in f["missing"]})
        checks = []
        if collect:
            checks.append("Registrer " + " og ".join(FACTORS[k][0] for k in collect) + ".")
        if compare:
            checks.append("Undersøk om mønsteret holder når " +
                          " og ".join(FACTORS[k][0] for k in compare) + " holdes fast.")
        if any(f["pattern"] == "same_recorded_context" for f in cases):
            checks.append("Gjenta målingen i samme kontekst og undersøk mulige målefeil.")
        if any(not f["prediction_failed"] for f in cases):
            checks.append("Prøv regelen i en ny sammenheng før den generaliseres.")
        factors = " og ".join(FACTORS[k][0] for k in fields)
        suggestions.append(dict(hypothesis=name, finding_indexes=indexes,
            question=f"Gjentas utfallet ved samme {factors} i en ny observasjon?",
            checks=checks, apply_automatically=False))
    return suggestions


def analyze(history):
    findings, pending = [], []
    patterns = defaultdict(list)
    for checkpoint in history:
        for track in checkpoint["tracks"]:
            rows = {fingerprint(r["ref"]): r for r in track["observations"]}
            for state in track["states"]:
                if state["status"] == "refuted" and state["changed"]:
                    item = _diagnose(track, state, rows, checkpoint["sequence"])
                    patterns[item["pattern"]].append(len(findings))
                    findings.append(item)
                elif checkpoint is history[-1] and state["status"] in ("possible_counterexample", "incomplete"):
                    pending.append(dict(entry_id=track["entry_id"], claim=track["claim"],
                                        hypothesis=state["id"], status=state["status"],
                                        reason=state["reason"]))
    summaries = []
    for pattern, indexes in sorted(patterns.items()):
        events = [findings[i] for i in indexes]
        distinct = {fingerprint(e["trigger"]) for e in events}
        checkpoints = sorted({e["sequence"] for e in events})
        summaries.append(dict(pattern=pattern, finding_indexes=indexes,
                              distinct_triggers=len(distinct), checkpoints=checkpoints,
                              recurring=len(distinct) > 1 and len(checkpoints) > 1,
                              next_check=events[0]["next_check"] if pattern != "missing_context"
                              else "Kontroller at alle nødvendige opplysninger er registrert før neste test."))
    result = dict(format="aha-hypothesis-review-11.2", head=history[-1]["head"] if history else None,
                  checkpoints=len(history), recommendations=_recommend(findings),
                  refutations=findings, patterns=summaries, unresolved=pending,
                  failed_predictions=sum(f["prediction_failed"] for f in findings),
                  distinct_triggers=len({fingerprint(f["trigger"]) for f in findings}),
                  exceptions=history[-1]["report"]["exceptions"] if history else [],
                  requires_review=True, causal_explanation_verified=False,
                  canonical_write=False, training_approved=0)
    result["receipt_sha256"] = fingerprint(result)
    return result
