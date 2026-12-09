# AHA AI 2.7 — bounded source-based study reasoning

The new rule-based engine accepts the existing pinned semantic-link bundle.
It follows only directed prerequisite_for edges, not arbitrary associations,
causal claims, contrasts or reverse edges. It can find a shortest documented
learning path between two records, or produce a topological prerequisite
sequence for a target. Every path step preserves exact reviewed evidence
and citations. It never creates a new semantic edge or asserts a new fact.
Cycles block study-plan generation. Unknown records, insufficient evidence
and search limits are explicit statuses, not fabricated answers. Traversal
is bounded to 8 hops and 2000 visited records. A path is not a logical proof.
No model weights are used by this module.

```
python knowledge/study_reasoning.py CORPUS CORPUS_SHA LINK_BUNDLE.json TARGET --start START
python knowledge/study_reasoning.py CORPUS CORPUS_SHA LINK_BUNDLE.json TARGET
```

Eight tests exercise synthetic paths, source retention, direction, relation
types, bounds, shortest paths, cycles, and verified corpus integration.
Production links and corpus remain unavailable; no production data is
imported or approved. This is not free-form reasoning or general language
understanding. The next step is a clearly labeled user-facing study-path
interface and a quality gate for the integrated prototype.
