# Dialectical insight discovery (synthetic prototype)

The purpose is to improve an existing insight, not maximize its number of connections.

1. An existing source-bound candidate and newly introduced sources are passed to the pinned Insight Engine V2 bridge.
2. The existing quality gate and relation classifier supply lexical retrieval diagnostics. Polarity, direction or causal-status conflict plus overlap >= 0.45 can nominate a possible tension. This threshold is an experimental retrieval heuristic, not a calibrated probability.
3. Both candidates must be eligible, have distinct source hashes and unambiguous exact evidence anchors. At least one evidence item must be marked as supporting on both sides. The roles are not semantically verified.
4. A deterministic challenge key prevents repeated notifications for identical candidates in the same selection/checkpoint. Same-domain challenges are allowed.
5. Human/AI semantic examination must establish shared subject, scope, conditions, evidence, alternative interpretation and actual intellectual value before proposing a revision. No automatic revision or canonical write is permitted.

The existing dialectical-history module supports retain/revise/unresolved/withdraw. Discovery does not yet connect its candidates to a generated revision; neither module calls a model or has access to private events. They do not implement a scheduler or production notifications.

## Quality bar for the next semantic evaluation

Include blinded source-bound positive and negative cases: genuine disagreement, distinct scope, negation in an irrelevant clause, similar wording but unrelated claim, same claim in different words, new limiting conditions, an exception that preserves a useful principle, and a genuine reason to withdraw. Evaluate discovery recall separately from reviewed contradiction precision and intellectual usefulness. Include cases requiring no output; no forced synthesis. Compare against the pinned lexical baseline before enabling any real event processing. Do not treat passing structural tests as proof of semantic competence.

Do not use private data in this synthetic harness. The production motor remains in EchoNetAHA/AHA-EchoNet.
