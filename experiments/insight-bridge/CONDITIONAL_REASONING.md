# AHA AI 4.5 — conditional multi-step reasoning

Uses the existing 4.4 hypothesis worksheet, recalculated from the pinned
upstream V2 bridge. Each input symbolic assignment references a verified
quote anchor in one selected hypothesis. The assignment's meaning is
supplied by the caller, not extracted or validated as true. Rules are
explicit assumptions, never automatically inferred from similarity.

A bounded acyclic signed-literal dependency graph supports at most 24
assignments and 16 rules, with up to six antecedents each. One rule per
conclusion; no rule conclusion may overwrite a source-bound assignment.
Conflicting assignments, missing premises and opposite literals block
dependent derivations. Cycles are rejected even in unused branches.
Output is a topologically ordered dependency trace with original evidence
and unverified assumptions, never a verified conclusion or canonical write.
The fixture combines shared metrics and local explanations, then derives
a candidate for a comparison study, not a claim of effectiveness.

Seven new tests cover two-step derivation, missing/contradictory premises,
cycles, input binding, opposite target and rejection of injected authority.
This is a small deterministic symbolic reasoner, not unrestricted logic,
language-model reasoning or automatic premise extraction. It complements
the existing reviewed prerequisite path engine; neither replaces the
canonical Insight Engine. Synthetic inputs only, no private data or
external inference. CI generates a report if tests pass.

4.4: both insight bridge runs passed (48161579955 and 48161565968).
4.5 next: independent audit of supplied reasoning trace and claims,
including source binding, blocked states and uncertainty labels.
