# Academy 10.4 — scoped evidence assessment

A controlled synthetic evidence layer distinguishes observations, hypotheses,
and secondary reports. Every source has a content hash and declared origin,
locator and exact text spans. A claim is keyed by scope, subject and property.
Only matching observations contribute to a support/challenge status; repeated
origin labels are not counted as independent sources, conflicting observations
are retained rather than majority-voted. Unknown wording blocks unqualified
single-sided status. Negative observations do not establish world truth.
Receipt replay and append-only source comparison preserve prior assessments.

Origin labels, source kind and statements are caller-provided and not
authenticated; this is a deterministic prototype, not natural-language
extraction, fact-checking or a neural model. It does not write to the insight
ledger, certify source independence, approve training, or use authentic data.
Thirteen tests cover scope, contradictions, duplicates, provenance, uncertainty
and replay. Also repair the 10.3 isolated proof module's import path.
