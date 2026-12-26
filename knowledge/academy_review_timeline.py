"""10.8. Cumulative proposals derived from a consistent local queue snapshot."""
import json
from copy import deepcopy

import academy_evidence_reasoning as evidence
from academy_evidence_revision import replay
from academy_revision_detection import detect
from pilot_rights_registry import fingerprint


def _track(ledger, journal):
    _, receipt = replay(ledger, journal)
    return dict(entry_id=journal["initial"]["entry_id"], claim=receipt["claim"],
                base_head=journal["head"], initial_status=receipt["status"],
                steps=[], conflict_steps=[], preview=deepcopy(journal))


def _advance(track, review, seq, source_id):
    preview = review["preview"]
    event = preview["events"][-1]
    change = event["comparison"]
    receipt = change["receipt"]
    added = [r for r in receipt["observations"] if r["source_id"] == source_id]
    previous = [r for r in receipt["observations"] if r["source_id"] != source_id]
    prior = {(r["origin"], r["polarity"]) for r in previous}
    new = {(r["origin"], r["polarity"]) for r in added} - prior
    opposing = sorted({origin for origin, polarity in new
                       if any(p != polarity for _, p in prior | new)})
    if opposing:
        track["conflict_steps"].append(seq)
    track["steps"].append(dict(sequence=seq, source_id=source_id,
        previous=change["previous_status"], current=receipt["status"],
        new_support=sorted(o for o, p in new if p == "support"),
        new_challenges=sorted(o for o, p in new if p == "challenge"),
        opposing_origins=opposing, event_id=event["id"]))
    track["preview"] = preview


def summarize(ledger, journals, context, rows, end):
    tracks = [_track(ledger, j) for j in sorted(journals, key=lambda j: j["head"])]
    result = dict(format="aha-review-timeline-10.8", context=context, requested=end,
                  through=0, waiting_at=None, tracks=tracks, exceptions=[],
                  requires_review=True, canonical_write=False, truth_verified=False,
                  training_approved=0)
    for seq, key, state, raw in rows:
        if seq != result["through"] + 1:
            raise ValueError("Missing queue history")
        if state == "pending":
            result["waiting_at"] = seq
            break
        if state == "rejected":
            result["exceptions"].append(dict(sequence=seq, reason="rejected"))
        elif state == "done":
            item = json.loads(raw)
            if not isinstance(item, dict) or item.get("id") != key:
                raise ValueError("Changed source identity")
            evidence.validate_source(item)
            try:
                records = evidence.parse(item)
            except ValueError:
                records = []
            # Free text remains searchable via queue.read. It cannot advance a claim.
            if not any(r["claim"] == t["claim"] for r in records for t in tracks):
                result["through"] = seq
                continue
            # Never combine persisted single-source previews. Reassess each source
            # against the proposed state built from earlier submissions.
            active = {t["preview"]["head"]: t for t in tracks}
            detection = detect(ledger, item, [t["preview"] for t in tracks])
            for review in detection["reviews"]:
                _advance(active[review["journal_head"]], review, seq, key)
            for skip in detection["skipped"]:
                result["exceptions"].append(dict(sequence=seq, **skip))
        else:
            raise ValueError("Unknown queue state")
        result["through"] = seq
    if result["waiting_at"] is None and result["through"] != end:
        raise ValueError("Incomplete queue snapshot")
    for track in tracks:
        _, receipt = replay(ledger, track["preview"])
        track["current_status"] = receipt["status"]
        track["support_origins"] = receipt["support_origins"]
        track["challenge_origins"] = receipt["challenge_origins"]
        track["within_origin_conflicts"] = receipt["within_origin_conflicts"]
        track["repeated_conflict"] = len(track["conflict_steps"]) > 1
        track["proposal"] = deepcopy(track["preview"]["events"][-1]["proposal"]
                             if track["steps"] else None)
        if track["repeated_conflict"]:
            track["proposal"]["open_question"] = (
                "Hvilke forskjeller i tidspunkt, metode eller kildeopphav "
                "kan forklare at observasjonene spriker gjentatte ganger?")
    result["receipt_sha256"] = fingerprint(result)
    return result
