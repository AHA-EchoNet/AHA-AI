# AHA AI 4.3 — cross-disciplinary insight preview

The 4.2 bridge passed all six workflow runs on 11f880959d06714d23bb650b22409d61d0cc2e40,
including upstream tests 48159180449 and 48159165591.

This extension uses the same pinned upstream gates, not a parallel
semantic classifier. It accepts explicit domain metadata (eight allowed
domains) separately from the strict synthetic bridge input. Each
candidate must pass the original quality gate and have exact,
unambiguous evidence offsets in its own source. The adapter filters
upstream relation decisions to equivalent/resonant pairs between
different domain labels and different source hashes. Duplicate text,
same-domain pairs, weak or uncertain relations and ambiguous evidence
are not shown as cross-domain candidates. Output keeps both separate
sources, insight texts, evidence quotes, source hashes and UTF-16 spans.
No merge, write, causal inference or independent corroboration is claimed.

An original synthetic fixture connects reporting in film production and
school evaluation: shared metrics alongside space for local explanation.
The two candidate texts deliberately express the same principle. This
checks the integration boundary and provenance, not autonomous discovery
of insights, general semantic accuracy or real-world evidence. Different
hashes do not prove source independence; domain labels are caller-provided.
Six new tests check source binding, duplication, domains, foreign quotes,
input validation and ambiguous quote offsets. CI uploads the synthetic
preview report after tests pass.

Next 4.4: a human-review worksheet for competing interpretations,
counterexamples, uncertainty and hypothesis evaluation, with a clear
distinction between evidence and inference. Do not treat AI-generated
answers as canonical source events. No private data or deployment.
