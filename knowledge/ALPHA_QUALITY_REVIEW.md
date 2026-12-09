# 4.9 — alpha readiness review (2026-12-08)

Historical evidence inspected directly in CI logs, not an automatically
verified release attestation. The snapshot binds the reviewed source revision
afecb0e019089f437dbd6b9598f1b56b7028c183 and the scaling experiment revision
15657578ba170f98e99859c564a22a9fdd3ab343.

- Knowledge: 155/155, run 48163263251.
- Micro: 95/95, run 48163263250.
- Insight bridge: 29/29, run 48163263199.
- Integrated local chat: two browser engines, three viewports each, run 48163263291.
- Static demo: run 48163263427 successful.
- Scaling: run 48162920534, aggregate job 147821504344, artifact 16220340700.
- Domain reading: run 48163250627, jobs 147821123216 and 147821123758.

Technical tests pass; learned competence does not. Base averaged 45%
and Large 29.44% on the same synthetic held-out items over two seeds.
Larger width did not improve this fixed-budget comparison. No default
model promotion. Domain reading: 25/72 and 28/72 with source, 24/72 and
28/72 without source. Only 1/24 and 4/24 complete counterbalanced
pairs; 0/24 correct unknown answers in both full-source arms.
These results are not independent real-world examinations.

Run:

    python knowledge/alpha_quality_review.py knowledge/alpha-quality-snapshot-4.9.json

The report validates internal consistency of a manually recorded historical
snapshot. It does not fetch CI or prove signatures, and it never authorizes
production. --require-production exits nonzero. Proposed future synthetic
targets per seed: 80% mixed-language test, 80% complete contrast pairs,
90% unknown answers. These provisional engineering targets are not
calibrated user-safety or product-release thresholds. Do not reuse these
already examined test sets as independent final tests after tuning.

## Next release boundary

A usable 5.0 beta remains blocked: reviewed real corpus, independent exam,
human usefulness review, end-to-end Insight/Reasoning connection to local
chat, physical iPad test and explicit release approval. The local chat
has knowledge, intent, memory and optional Micro text; the Insight V2
bridge and conditional reasoning are still separate synthetic tools.
No public deployment or real data import.

Next: improve source-reading and explicit abstention with varied training
templates, measure on newly held-out groups; integrate a read-only
synthetic Insight preview in local chat before considering a private alpha.
