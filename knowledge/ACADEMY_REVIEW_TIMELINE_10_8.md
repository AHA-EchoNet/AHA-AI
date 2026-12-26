# Cumulative review preview

Call queue.timeline() after a batch, or queue.timeline(through=12) to replay
the first twelve submissions. The sequence is local insertion order, not the
date of the underlying observation. The snapshot stops at the first pending
row. Rejected inputs and skipped evidence appear in exceptions. Check these
before using any preview, especially capacity and locator_changed. A journal
holds up to 64 sources including its starting inventory. Later evidence that
does not fit needs manual review.

Each track starts from a supplied 10.5 journal. The queue re-evaluates
matching sources against the evolving proposal. A conflict step adds a new
origin and polarity pair opposed by an existing or simultaneous observation.
Repeated conflict means at least two such steps, including new support facing
an earlier challenge. It does not establish independent corroboration.
Free-text suggestions remain in queue.read(source_id).

The returned preview can be replayed with academy_evidence_revision.replay.
The follow-up question in proposal is separate from the journal. Preserve
the receipt hash externally to compare later reconstructions. This digest
does not authenticate authors or prevent database edits. Keep the output
private. No canonical history or individual queue result is changed.
Timeline generation is on demand and may take seconds for long histories.
