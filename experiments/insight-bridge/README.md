# AHA AI 4.2 — existing Insight Engine bridge

The canonical Insight Engine remains in EchoNetAHA/AHA-EchoNet. This
experiment calls the real existing V2 quality gate and relation classifier
at pinned revision b9741997b7b3f53ccdd596b8233e15dcf6fa99b0. No upstream
implementation is copied into AHA-AI. The test workflow checks out just
the two public source files at the pinned revision, validates each Git
blob ID, and runs original synthetic fixtures in Node. The VM is a narrow
execution context for the trusted pinned modules, not a general security
sandbox for arbitrary code.

The adapter requires exact synthetic source IDs, SHA-256 of each source,
strict candidate fields, bounded text and evidence, rejects extra context
fields, and uses the actual upstream evaluateCandidate and classifySet
functions. Non-exact evidence cannot enter the relation classifier.
Output contains quality decisions and tentative relation labels, not write
authority, automatic merges or canonical insight records. No network
calls at runtime, no model generation, no private notes, memory or profile.
Synthetic mode is a contract for controlled tests, not a technical proof
that arbitrary user-supplied text is synthetic. Do not submit real data.

Next: extend the boundary with source-backed cross-disciplinary evidence,
evaluate quality with people, and connect the existing synthesis contract
only after explicit review of the provider and source-data policy. The
existing SourceEvent/Signal/Insight architecture and separate activation
gates remain unchanged. No production deployment or live storage access.

Upstream:
- https://github.com/EchoNetAHA/AHA-EchoNet/blob/b9741997b7b3f53ccdd596b8233e15dcf6fa99b0/js/ahaInsightQualityGateV2.js
- https://github.com/EchoNetAHA/AHA-EchoNet/blob/b9741997b7b3f53ccdd596b8233e15dcf6fa99b0/js/ahaInsightRelationClassifierV2.js
- https://github.com/EchoNetAHA/AHA-EchoNet/blob/b9741997b7b3f53ccdd596b8233e15dcf6fa99b0/docs/AHA_INSIGHT_CONTRACT.md

The independent canonical-quality replay additionally pins sixteen existing
EchoNet modules, including the chat-ingest runtime required by the upstream
model pilot. Literal differences in amount, time, scope or modality are
review cues, not contradictions or automatically approved knowledge. The
local Fagverk review uses exact source spans and does not write canonical
records. New candidate integration requires commit-scoped CI.
