"""11.1. Local, append-only snapshots of deterministic hypotheses."""
import json

from academy_review_explanations import _annotations
from academy_review_hypotheses import generate
from pilot_rights_registry import fingerprint


def read(db, context):
    db.execute("""CREATE TABLE IF NOT EXISTS hypothesis_history (
        seq INTEGER PRIMARY KEY, digest TEXT UNIQUE NOT NULL, body TEXT NOT NULL)""")
    result = []
    previous = None
    for seq, digest, raw in db.execute("SELECT seq,digest,body FROM hypothesis_history ORDER BY seq"):
        body = json.loads(raw)
        if (seq != len(result) + 1 or body["previous"] != previous or body["context"] != context
                or body["sequence"] != seq or fingerprint(body) != digest):
            raise ValueError("Broken hypothesis history")
        result.append(dict(body, head=digest))
        previous = digest
    return result


def _evaluate(fields, observations):
    known, incomplete = {}, []
    for row in observations:
        if not all(k in row for k in fields):
            incomplete.append(row)
            continue
        key = tuple(row[k] for k in fields)
        old = known.setdefault(key, row)
        if row["polarity"] != old["polarity"]:
            return "refuted", dict(first=old["ref"], second=row["ref"],
                                   context=dict(zip(fields, key)))
    if incomplete:
        for row in incomplete:
            for other in observations:
                if row["polarity"] != other["polarity"] and all(
                        k not in row or k not in other or row[k] == other[k] for k in fields):
                    return "possible_counterexample", dict(first=other["ref"], second=row["ref"],
                        missing=[k for k in fields if k not in row or k not in other])
        return "incomplete", dict(first=incomplete[0]["ref"])
    return "consistent", None


def _evolve(prior, explanation, report):
    result = []
    for track, generated in zip(explanation["tracks"], report["tracks"]):
        key = fingerprint([track["entry_id"], track["claim"]])
        old = next((t for t in prior if t["key"] == key), None)
        rows = track["observations"]
        if old:
            # Labels can be added but never overwritten or removed.
            for i, original in enumerate(old["observations"]):
                if i >= len(rows) or not original.items() <= rows[i].items():
                    raise ValueError("Previously recorded observations changed")
        earlier = {h["id"]: h for h in old["states"]} if old else {}
        current = {h["id"]: h for h in generated["hypotheses"]}
        states = []
        old_refs = {fingerprint(r["ref"]) for r in old["observations"]} if old else set()
        new_refs = [r["ref"] for r in rows if fingerprint(r["ref"]) not in old_refs]
        for name in sorted(earlier.keys() | current.keys()):
            prev = earlier.get(name)
            candidate = current.get(name)
            hypothesis = candidate or prev["hypothesis"]
            status, reason = _evaluate(hypothesis["fields"], rows)
            if status == "consistent" and not candidate:
                status = "superseded_by_simpler_rule"
            before = prev["status"] if prev else None
            states.append(dict(id=name, hypothesis=hypothesis, previous_status=before,
                               status=status, changed=status != before, reason=reason,
                               new_observations=new_refs))
        result.append(dict(key=key, entry_id=track["entry_id"], claim=track["claim"],
                           observations=rows, states=states))
    if prior and [t["key"] for t in prior] != [t["key"] for t in result]:
        raise ValueError("Journal bindings changed")
    return result


def save(queue, annotations, through, expected_head):
    history = queue.hypothesis_history()
    last = history[-1] if history else None
    if expected_head != (last["head"] if last else None):
        raise ValueError("Stale hypothesis history")
    index = _annotations(last["annotations"] if last else [])
    for key, values in _annotations(annotations).items():
        old = index.setdefault(key, {})
        if any(k in old and old[k] != v for k, v in values.items()):
            raise ValueError("Cannot overwrite a prior annotation")
        old.update(values)
    labels = [dict(source_id=k[0], start=k[1], **v) for k, v in sorted(index.items())]
    explanation = queue.explain(labels, through=through)
    cutoff = explanation["through"]
    if explanation["waiting_at"] is not None or (last and cutoff < last["through"]):
        raise ValueError("Pending or older queue snapshot")
    report = generate(explanation)
    tracks = _evolve(last["tracks"] if last else [], explanation, report)
    body = dict(format="aha-hypothesis-history-11.1", context=queue._context,
                sequence=len(history)+1, previous=expected_head, through=cutoff,
                annotations=labels, tracks=tracks, report=report, canonical_write=False,
                truth_verified=False, training_approved=0)
    digest = fingerprint(body)
    with queue._transaction() as db:
        current = db.execute("SELECT digest FROM hypothesis_history ORDER BY seq DESC LIMIT 1").fetchone()
        if (current[0] if current else None) != expected_head:
            raise ValueError("Concurrent hypothesis update")
        if last and last["report"]["receipt_sha256"] == report["receipt_sha256"]:
            return last
        db.execute("INSERT INTO hypothesis_history VALUES (?,?,?)",
                   (body["sequence"], digest, json.dumps(body, ensure_ascii=False)))
    return dict(body, head=digest)


def verified_history(queue, expected_head):
    history = queue.hypothesis_history()
    if (history[-1]["head"] if history else None) != expected_head:
        raise ValueError("Unexpected hypothesis history head")
    prior = []
    for saved in history:
        explanation = queue.explain(saved["annotations"], through=saved["through"])
        report = generate(explanation)
        tracks = _evolve(prior, explanation, report)
        if (fingerprint(report) != fingerprint(saved["report"])
                or fingerprint(tracks) != fingerprint(saved["tracks"])):
            raise ValueError("Hypothesis checkpoint does not replay")
        prior = tracks
    return history


def verify(queue, expected_head):
    return len(verified_history(queue, expected_head))
