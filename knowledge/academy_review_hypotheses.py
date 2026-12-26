"""11.0. Minimal deterministic patterns and discriminating follow-up observations."""
from itertools import combinations
from copy import deepcopy

from academy_review_explanations import FACTORS
from pilot_rights_registry import fingerprint

FIELDS = tuple(FACTORS)
LIMIT = 4096


def _models(rows):
    available = [k for k in FIELDS if all(k in r for r in rows)]
    models, rejected = {}, []
    for size in range(1, len(available) + 1):
        for fields in combinations(available, size):
            if any(set(smaller) <= set(fields) for smaller in models):
                continue
            rules = {}
            for row in rows:
                key = tuple(row[k] for k in fields)
                previous = rules.setdefault(key, row)
                if previous["polarity"] != row["polarity"]:
                    rejected.append(dict(fields=list(fields), first=previous["ref"],
                                         second=row["ref"]))
                    break
            else:
                models[fields] = rules
    return available, models, rejected


def _describe(fields, rules):
    name = " og ".join(FACTORS[k][0] for k in fields)
    return dict(id="+".join(fields), fields=list(fields),
                hypothesis=f"Ved samme {name} vil nye observasjoner gi samme utfall.",
                falsifier=f"Et motsatt utfall ved samme {name} avkrefter denne regelen.",
                rules=[dict(when=dict(zip(fields, key)), predicts=row["polarity"],
                            witness=row["ref"]) for key, row in sorted(rules.items())],
                verified=False)


def _plan(rows, available, models):
    observed = sorted({tuple(r[k] for k in available) for r in rows})
    seen = set(observed)
    choices = [sorted({r[k] for r in observed}) for k in range(len(available))]
    best, score, count = None, 0, 0
    for base in observed:
        for i, values in enumerate(choices):
            for value in values:
                candidate = base[:i] + (value,) + base[i+1:]
                if candidate in seen:
                    continue
                if count == LIMIT:
                    return best, count, True
                seen.add(candidate)
                count += 1
                context = dict(zip(available, candidate))
                votes = {"support": [], "challenge": [], "unknown": []}
                for fields, rules in models.items():
                    rule = rules.get(tuple(context[k] for k in fields))
                    votes[rule["polarity"] if rule else "unknown"].append("+".join(fields))
                split = len(votes["support"]) * len(votes["challenge"])
                if split > score:
                    score = split
                    best = dict(context=context, changed=available[i], baseline=dict(zip(available, base)),
                                predictions=votes, separated_pairs=score,
                                if_support_reject=votes["challenge"], if_challenge_reject=votes["support"])
    return best, count, False


def _track(track):
    rows = track["observations"]
    result = dict(entry_id=track["entry_id"], claim=track["claim"],
                  evidence_sha256=track["evidence_sha256"], hypotheses=[], rejected=[],
                  next_observation=None, examined=0, truncated=False,
                  missing=[k for k in FIELDS if any(k not in r for r in rows)])
    if len({r["polarity"] for r in rows}) < 2:
        result["status"] = "no_conflict"
        return result
    available, models, result["rejected"] = _models(rows)
    result["hypotheses"] = [_describe(k, v) for k, v in models.items()]
    if not models:
        result["status"] = "missing_context" if result["missing"] else "no_consistent_rule"
    elif len(models) == 1:
        result["status"] = "replicate"
    else:
        best, count, limited = _plan(rows, available, models)
        result.update(next_observation=best, examined=count, truncated=limited,
                      status="compare" if best else "no_split_found")
    if models and not result["next_observation"]:
        first = result["hypotheses"][0]
        result["replication"] = dict(hypothesis=first["id"], **first["rules"][0])
    return result


def generate(report):
    if (report["format"] != "aha-review-explanations-10.9" or
            fingerprint({k: v for k, v in report.items() if k != "receipt_sha256"})
            != report["receipt_sha256"]):
        raise ValueError("Invalid explanation receipt")
    tracks = [_track(t) for t in deepcopy(report["tracks"])]
    shared = []
    for left, right in combinations(tracks, 2):
        a, b = left["claim"], right["claim"]
        if (a["scope"] == b["scope"] or (a["subject"], a["property"]) !=
                (b["subject"], b["property"])):
            continue
        for one in left["hypotheses"]:
            for two in right["hypotheses"]:
                if one["id"] != two["id"]:
                    continue
                def index(h):
                    return {tuple(r["when"][k] for k in h["fields"]): r for r in h["rules"]}
                x, y = index(one), index(two)
                overlap = sorted(x.keys() & y.keys())
                if not overlap:
                    continue
                counter = next((key for key in overlap if x[key]["predicts"] != y[key]["predicts"]), None)
                key = counter or overlap[0]
                transfer = None
                if counter is None:
                    for source, target, claim in ((x, y, b), (y, x, a)):
                        unseen = sorted(source.keys() - target.keys())
                        if unseen:
                            transfer = dict(target=claim, **source[unseen[0]])
                            break
                shared.append(dict(test=transfer, hypothesis=one["id"], claims=[a, b], overlap=len(overlap),
                                   status="counterexample" if counter else ("test_transfer" if transfer else "replicate"),
                                   witnesses=[x[key], y[key]], verified=False))
    result = dict(format="aha-review-hypotheses-11.0", explanation_sha256=report["receipt_sha256"],
                  through=report["through"], waiting_at=report["waiting_at"],
                  exceptions=deepcopy(report["exceptions"]), tracks=tracks, cross_scope=shared,
                  requires_review=True, canonical_write=False, truth_verified=False, training_approved=0)
    result["receipt_sha256"] = fingerprint(result)
    return result
