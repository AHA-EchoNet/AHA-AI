# AHA AI 4.2 — existing Insight Engine bridge

The canonical Insight Engine remains in EchoNetAHA/AHA-EchoNet. This
experiment calls the real existing V2 quality gate and relation classifier
at pinned revision 007f27cccf76a4a9aff5c49681a944009798c6d0. No upstream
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
- https://github.com/EchoNetAHA/AHA-EchoNet/blob/007f27cccf76a4a9aff5c49681a944009798c6d0/js/ahaInsightQualityGateV2.js
- https://github.com/EchoNetAHA/AHA-EchoNet/blob/007f27cccf76a4a9aff5c49681a944009798c6d0/js/ahaInsightRelationClassifierV2.js
- https://github.com/EchoNetAHA/AHA-EchoNet/blob/007f27cccf76a4a9aff5c49681a944009798c6d0/docs/AHA_INSIGHT_CONTRACT.md

4.1 verification: knowledge run 48158499747 passed all 152 tests,
including the three library readiness tests. Integrated local chat run
48158499615 passed. New 4.2 upstream bridge tests still need CI.
