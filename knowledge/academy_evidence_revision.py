"""Local 10.5 review journal. The reviewer declares the claim-to-entry link."""
from copy import deepcopy

import academy_evidence_reasoning as evidence
import academy_insight_history as history
from pilot_rights_registry import fingerprint


def start(ledger, entry_id, target, sources):
    candidates = history.compare(ledger, [target["subject"]])
    if not any(m["entry_id"] == entry_id for m in candidates["matches"]):
        raise ValueError("Select a current comparison candidate for this subject")
    receipt = evidence.assess(target, sources)
    body = dict(format="aha-evidence-journal-10.5", entry_id=entry_id, ledger_head=ledger["head"],
                claim=deepcopy(target), sources=deepcopy(list(sources)), receipt=receipt,
                canonical_write=False, truth_verified=False, training_approved=0)
    return dict(initial=body, events=[], head=fingerprint(body))


def proposal(target, receipt, added):
    status = receipt["status"]
    claim = f'{target["subject"]} er {target["property"]} i {target["scope"]}'
    descriptions = {
        "reported_support": "Observasjoner støtter påstanden",
        "reported_challenge": "Observasjoner taler mot påstanden",
        "conflicting_observations": "Observasjoner peker i begge retninger for påstanden",
        "incomplete_review": "Utolkede kilder begrenser vurderingen av påstanden",
        "insufficient_observations": "Det mangler observasjoner for påstanden",
    }
    observations = [r for r in receipt["observations"] if r["source_id"] in added]
    unknown = any(r["source_id"] in added for r in receipt["unsupported_sources"])
    if not observations and not unknown:
        return None
    return dict(synthesis=f'{descriptions[status]} «{claim}».',
                preserved_support=receipt["support_origins"],
                challenges=receipt["challenge_origins"],
                requires_manual_parse=bool(receipt["unsupported_sources"]),
                open_question="Hvilke uavhengige observasjoner kan avklare påstanden?",
                requires_review=True)


def _event(previous, target, sources, receipt, additions):
    combined = sources + additions
    change = evidence.compare(target, sources, combined, receipt)
    current = change["receipt"]
    body = dict(previous=previous, additions=deepcopy(additions), comparison=change,
                proposal=proposal(target, current, change["new_source_ids"]))
    return dict(id=fingerprint(body), **body)


def replay(ledger, journal):
    initial = journal["initial"]
    target = initial["claim"]
    sources = initial["sources"]
    history.validate(ledger)
    prefix = history.empty()
    for entry in ledger["entries"]:
        prefix["entries"].append(entry)
        prefix["head"] = entry["id"]
        if prefix["head"] == initial["ledger_head"]:
            break
    original = start(prefix, initial["entry_id"], target, sources)
    if original["initial"] != initial or not isinstance(journal["events"], list):
        raise ValueError("Invalid initial assessment")
    head, receipt = original["head"], initial["receipt"]
    for event in journal["events"]:
        additions = event["additions"]
        if not additions or event != _event(head, target, sources, receipt, additions):
            raise ValueError("Invalid review event")
        head = event["id"]
        sources = sources + additions
        receipt = event["comparison"]["receipt"]
    if journal["head"] != head or set(journal) != set(original):
        raise ValueError("Invalid journal head or schema")
    return deepcopy((sources, receipt))


def revise(ledger, journal, additions, *, expected_head):
    """Return a new serializable journal. Never replace the original synthesis."""
    if expected_head != journal["head"] or not isinstance(additions, list) or not additions:
        raise ValueError("Stale head or empty update")
    sources, receipt = replay(ledger, journal)
    start(ledger, journal["initial"]["entry_id"], journal["initial"]["claim"], sources)
    event = _event(expected_head, journal["initial"]["claim"], sources, receipt, additions)
    result = deepcopy(journal)
    result["events"].append(event)
    result["head"] = event["id"]
    return result
