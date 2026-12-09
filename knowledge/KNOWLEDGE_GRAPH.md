# AHA AI 2.4 — metadata knowledge graph

The graph derives solely from the frozen, checksum-verified non-quiz retrieval index.
It uses four node types: records, review groups, canonical fact identifiers and
source versions. The three edge types are explicit metadata links, not learned
semantic claims. Shared sources do not make two records related. Shared canonical
fact IDs are stronger review links than shared group IDs, but neither proves a
causal relation or factual truth. Quiz, validation and test files are never opened.
The graph is built deterministically and stored only at an explicitly chosen
output path. A missing record returns abstention. Related record excerpts retain
their original source evidence. No public deployment or new source approval.

```
python knowledge/knowledge_graph.py /tmp/aha-corpus "$(cat /tmp/aha-corpus/manifest.sha256)" --allow-demo --out /tmp/aha-graph.json
python knowledge/knowledge_graph.py /tmp/aha-corpus "$(cat /tmp/aha-corpus/manifest.sha256)" --allow-demo --record demo-4
```

The five new tests cover typed graph structure, provenance, deterministic ordering,
invalid cross-group fact IDs, duplicate and held-out records, demo opt-in and
tampered indexes. Next: explicitly reviewed semantic links with quoted evidence,
rather than invented relations. The current demo may have no related records
because its small non-quiz topics are mostly isolated. No real content imported.
