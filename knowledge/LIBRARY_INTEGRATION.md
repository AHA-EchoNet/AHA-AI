# AHA AI 4.1 — language library intake

Pinned metadata snapshot: library-snapshot-2026-12-08.json.
Source revision 007f27cccf76a4a9aff5c49681a944009798c6d0 in
EchoNetAHA/AHA-EchoNet. 1170 dictionary entries (700 source-checked),
1005 expressions (all drafts, 438 with verified meaning evidence).
This gives 1138 potential review items, not approved training rows.

Download exact source files privately at the pinned revision, then:

    python knowledge/library_readiness.py /private/intake.nb.json /private/nb.json --revision 007f27cccf76a4a9aff5c49681a944009798c6d0 --out /private/aha-language-review

The program uses existing adapters and creates two unapproved review
queues plus a counts-only report outside Git worktrees. Review digest is
SHA-256 of exact input bytes, not the Git blob SHA. No text copied into
public repo, no approvals assumed, no training triggered. Follow
SOURCE_REVIEW.md for individual permissions, canonical groups and
production freeze. Idiom meanings also need editorial review upstream.
No raw source files or personal information in committed snapshot.

## Existing Insight Engine integration discovery

The existing canonical motor is in EchoNetAHA/AHA-EchoNet at the same
revision, not a blank project. Read:
- docs/AHA_INSIGHT_CONTRACT.md
- docs/AHA_INSIGHT_ENGINE_V2_COMPLETION_2026-08-20.md
- docs/AHA_PRODUCT_GAPS_AND_INSIGHT_PRIORITY_2026-10-23.md

The contract explicitly retains js/insightsChamber.js and distinguishes
SourceEvent, Signal and Insight. Existing V2 docs report nine implemented
semantic blocks, with controlled write and source-isolation constraints.
The October product assessment says usefulness still needs independent
human evaluation; structural scores do not prove insight quality.

Next 4.2: inspect the existing read-only contract and adapters
(js/ahaChatInsightPipeline.js, js/ahaInsightRelationClassifierV2.js,
js/ahaInsightQualityGateV2.js, server/ahaInsightSynthesisContractV2.js).
Build an explicit source-bound integration boundary, first synthetic
fixtures, with no canonical writes, no private profile or chat data,
no migration, no activation or external model calls. AHA-generated
draft answers must not become canonical source events or insight
evidence. Reuse the current engine rather than create a parallel one.
Keep observations distinct from interpretations and hypotheses. Human
usefulness review remains required. This is a discovery/design handoff,
not a working insight integration.
