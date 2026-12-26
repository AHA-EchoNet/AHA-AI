"""10.6: detect review needs for one local source without changing memory."""
import re
from collections import defaultdict

import academy_concept_network as concepts
import academy_evidence_reasoning as evidence
import academy_evidence_revision as revision
import academy_insight_history as history


def vocabulary():
    """Whole words and authored senses only. Never infer a claim from free text."""
    vocab = defaultdict(set)
    for node in concepts.build()["nodes"]:
        for form in [node["id"], node["label"].split(":")[0], *node["forms"]]:
            vocab[form.casefold()].add(node["id"])
    return {k: sorted(v) for k, v in sorted(vocab.items())}


def lookup(text, vocab):
    words = text.casefold()
    return {form: ids for form, ids in vocab.items()
            if re.search(r"(?<![\w-])" + re.escape(form) + r"(?![\w-])", words)}


def detect(ledger, source, journals=()):
    """Return previews only. Supply current journal snapshots, one per entry/claim."""
    history.validate(ledger)
    evidence.validate_source(source)
    if not isinstance(journals, (list, tuple)) or len(journals) > history.MAX_PRIORS:
        raise ValueError("Expected up to eight journal snapshots")
    try:
        records = evidence.parse(source)
    except ValueError:
        records = []
    # Keep locators, scope names and properties out of subject matching.
    terms = [r["claim"]["subject"] for r in records]
    vocab = vocabulary()
    hits = lookup(source["text"], vocab) if not records else {
        term: vocab[term] for term in sorted(set(terms)) if term in vocab}
    ids = sorted({values[0] for values in hits.values() if len(values) == 1})
    matches = history.compare(ledger, ids) if ids else {"matches": [], "total_matches": 0}
    result = dict(format="aha-review-detection-10.6", ledger_head=ledger["head"],
                  source_id=source["id"], mode="controlled" if records else "text_only",
                  ambiguous={k: v for k, v in hits.items() if len(v) > 1},
                  candidates=[m["entry_id"] for m in matches["matches"]],
                  total_candidates=matches["total_matches"], reviews=[], skipped=[],
                  canonical_write=False, truth_verified=False, training_approved=0)
    seen = set()
    pending = defaultdict(list)
    for journal in journals:
        sources, prior = revision.replay(ledger, journal)
        target = prior["claim"]
        entry = journal["initial"]["entry_id"]
        key = (entry, target["scope"], target["subject"], target["property"])
        if key in seen:
            raise ValueError("Competing journal snapshots")
        seen.add(key)
        relevant = [r for r in records if r["claim"] == target]
        if not relevant:
            continue
        ref = dict(entry_id=entry, journal_head=journal["head"], claim=target)
        current = history.compare(ledger, [target["subject"]])["matches"]
        if entry not in {m["entry_id"] for m in current}:
            reason = "inactive_or_outside_window"
        elif len(hits.get(target["subject"], [])) != 1:
            reason = "ambiguous_subject"
        elif not any(r["kind"] == "observation" for r in relevant):
            reason = "no_observation"
        else:
            pending[key[1:]].append((ref, journal, sources, prior))
            continue
        result["skipped"].append(dict(ref, reason=reason))

    for group in pending.values():
        for ref, journal, sources, prior in group:
            if len(group) > 1:
                reason = "multiple_bindings"
            elif source["id"] in prior["source_ids"]:
                reason = "already_seen"
            elif any((s["origin"], s["locator"]) == (source["origin"], source["locator"])
                     for s in sources):
                reason = "locator_changed"
            elif len(sources) >= evidence.MAX_SOURCES:
                reason = "capacity"
            else:
                preview = revision.revise(ledger, journal, [source], expected_head=journal["head"])
                event = preview["events"][-1]
                after = event["comparison"]["receipt"]
                fields = ("support_origins", "challenge_origins")
                if any(prior[k] != after[k] for k in fields):
                    result["reviews"].append(dict(ref, preview=preview,
                        status_changed=prior["status"] != after["status"]))
                    continue
                reason = "repeated_origin"
            result["skipped"].append(dict(ref, reason=reason))
    return result
