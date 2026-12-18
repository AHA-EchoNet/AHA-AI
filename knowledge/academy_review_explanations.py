"""10.9. Test single-factor explanations, never infer a cause from association."""
from collections import defaultdict
from copy import deepcopy

from academy_evidence_revision import replay
from pilot_rights_registry import fingerprint


FACTORS = {
    "origin": ("kildeopphav", "Sammenlign ulike kildeopphav med samme metode i samme tidsrom."),
    "period": ("tidsrom", "Gjenta observasjonen i ulike tidsrom med samme metode og kildeopphav."),
    "method": ("metode", "Bruk ulike metoder i samme tidsrom og med samme kildeopphav."),
}


def _annotations(rows):
    if not isinstance(rows, (list, tuple)):
        raise ValueError("Expected observation annotations")
    index = {}
    for row in rows:
        if (not isinstance(row, dict) or not {"source_id", "start"} <= row.keys()
                or not set(row) <= {"source_id", "start", "period", "method"}
                or len(row) < 3 or not isinstance(row["source_id"], str)
                or type(row["start"]) is not int or row["start"] < 0):
            raise ValueError("Invalid observation reference")
        key = (row["source_id"], row["start"])
        if key in index:
            raise ValueError("Duplicate annotation")
        values = {k: row[k] for k in ("period", "method") if k in row}
        if any(not isinstance(v, str) or not v or v != v.strip() or len(v) > 80
               for v in values.values()):
            raise ValueError("Invalid context label")
        index[key] = values
    return index


def _matched_pair(factor, observations):
    """Find a witness where only the tested label differs among declared factors."""
    controls = [k for k in FACTORS if k != factor]
    groups = defaultdict(dict)
    for obs in observations:
        if not FACTORS.keys() <= obs.keys():
            continue
        key = tuple(obs[k] for k in controls)
        group = groups[key]
        opposite = "support" if obs["polarity"] == "challenge" else "challenge"
        for value, ref in group.get(opposite, {}).items():
            if value != obs[factor]:
                return {"same": dict(zip(controls, key)), opposite: ref, obs["polarity"]: obs["ref"]}
        group.setdefault(obs["polarity"], {}).setdefault(obs[factor], obs["ref"])
    return None


def _alternative(factor, observations):
    label, question = FACTORS[factor]
    groups = defaultdict(dict)
    missing = []
    for obs in observations:
        if factor in obs:
            groups[obs[factor]].setdefault(obs["polarity"], obs["ref"])
        else:
            missing.append(obs["ref"])
    # One witness per polarity and group. No majority vote or pair weighting.
    against = [dict(value=k, **v) for k, v in sorted(groups.items()) if len(v) == 2]
    exclusive = {p: [(k, v[p]) for k, v in sorted(groups.items()) if set(v) == {p}]
                 for p in ("support", "challenge")}
    compatible = []
    if all(exclusive.values()):
        for polarity, rows in exclusive.items():
            compatible.extend(dict(value=k, polarity=polarity, ref=ref) for k, ref in rows)
    if against:
        status = "counterexample"
    elif missing:
        status = "missing_context"
    else:
        status = "consistent_pattern"
    return dict(factor=factor, hypothesis=f"Forskjeller i {label} alene kan forklare spriket.",
                status=status, compatible_examples=compatible, counterexamples=against,
                matched_pair=_matched_pair(factor, observations),
                missing=missing, next_check=(f"Dokumenter {label} for manglende observasjoner. "
                                             if missing else "") + question,
                cause_verified=False)


def _synthesis(observations):
    if len({r["polarity"] for r in observations}) < 2:
        return dict(alternatives=[], conclusion="no_observed_conflict",
                    synthesis="Det er ikke registrert motstridende observasjoner.")
    options = [_alternative(k, observations) for k in FACTORS]
    possible = [FACTORS[o["factor"]][0] for o in options if o["status"] == "consistent_pattern"]
    if len(possible) > 1:
        status = "competing_patterns"
        text = "Flere forhold følger skillet mellom observasjonene. Varier ett forhold om gangen."
    elif possible:
        status = "one_observed_pattern"
        text = f"Observasjonene fordeler seg etter {possible[0]}. Årsaken er fortsatt uavklart."
    elif any(o["missing"] and not o["counterexamples"] for o in options):
        status = "insufficient_context"
        text = "Opplysninger mangler for å skille forklaringene."
    else:
        status = "all_single_factors_challenged"
        text = "Alle tre enkeltforklaringene møter moteksempler. Undersøk samspill og målefeil."
    return dict(alternatives=options, conclusion=status, synthesis=text)


def explain(ledger, timeline, annotations=()):
    if timeline["receipt_sha256"] != fingerprint({k: v for k, v in timeline.items()
                                                  if k != "receipt_sha256"}):
        raise ValueError("Timeline receipt mismatch")
    index = _annotations(annotations)
    used = set()
    tracks = []
    for track in timeline["tracks"]:
        _, receipt = replay(ledger, track["preview"])
        observations = []
        for row in receipt["observations"]:
            key = (row["source_id"], row["start"])
            used.add(key)
            observations.append(dict(ref=dict(source_id=key[0], start=key[1]),
                                     origin=row["origin"], polarity=row["polarity"],
                                     **index.get(key, {})))
        tracks.append(dict(entry_id=track["preview"]["initial"]["entry_id"],
                           claim=receipt["claim"], evidence_sha256=receipt["receipt_sha256"],
                           observations=observations, **_synthesis(observations)))
    if index.keys() - used:
        raise ValueError("Annotation outside reviewed observations")
    result = dict(format="aha-review-explanations-10.9", timeline_sha256=timeline["receipt_sha256"],
                  through=timeline["through"], waiting_at=timeline["waiting_at"],
                  exceptions=deepcopy(timeline["exceptions"]), tracks=tracks,
                  context_verified=False, truth_verified=False, canonical_write=False,
                  requires_review=True, training_approved=0)
    result["receipt_sha256"] = fingerprint(result)
    return result
