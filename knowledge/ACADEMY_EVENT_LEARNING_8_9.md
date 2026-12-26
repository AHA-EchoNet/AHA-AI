# Academy 8.9 — explicit event-driven review planning

Four local input types (text, observation, source, reflection) generate
deterministic review plans. The authored vocabulary and existing graph supply
exact whole-word candidate senses and offsets, not automatic disambiguation.
The prior proposal history is queried for up to eight matches. Up to eight
graph questions are ranked by shared endpoints. Unmapped inputs abstain.

The caller supplies an event key; repeated identical events are idempotent
within this queue, conflicting reuse fails. A hash-linked queue of up to 256
events retains the original event and the history head used for its plan.
The queue is a pure local data structure; the caller must implement atomic
storage, access controls and concurrency. Hashes are not signatures.
A source reference is unverified and is never fetched by this module.

```python
from academy_event_learning import empty, event, ingest, summary
queue = empty()
incoming = event("note-1", "reflection", "Dannelse og kunnskap.")
queue = ingest(queue, incoming, history, expected_head=queue["head"])
```

No background processing, chat hooks, model calls, factual verification,
canonical writes or training. User inputs remain private; public tests use
constructed fixtures and aggregate summaries only. Actual review decisions
must still pass the existing 8.7 gate.
