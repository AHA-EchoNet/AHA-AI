# Academy 8.8 — local insight proposal history

A pure Python append-only history preserves structurally reviewed concept
revision proposals, full local decision records and exact evidence references.
The append function replays the 8.7 review gate rather than trusting an
arbitrary preview. A revision retains its prior hypothesis and points to the
previous proposal for the same edge; no previous entry is changed.

The SHA-256 linked chain detects accidental modification against a trusted
head, not malicious rewriting of the entire history. It is not a signature,
authorization service, or independently verified source archive.
The caller supplies the expected head and must handle atomic persistence,
concurrency, privacy and access control. There is no database integration yet.

Comparison selects at most eight proposals by explicit shared concept IDs,
then recency; superseded proposals are optional. It does not infer new facts,
measure semantic similarity or generate a synthesis. A capacity of 512 local
proposals keeps this pilot bounded.

```python
from academy_insight_history import empty, append_review, compare, summary
ledger = empty()
ledger = append_review(ledger, sheet, decisions, expected_head=ledger["head"])
candidates = compare(ledger, ["knowledge"], include_superseded=True)
```

Authentic cases remain pending until a reviewer supplies actual decisions.
No real memory is seeded in public CI; only synthetic fixtures are used.
No canonical writes, training approval, automatic ingestion or chat UI.
