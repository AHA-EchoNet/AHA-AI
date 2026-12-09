# AHA AI 2.5 — reviewed semantic links

The 2.4 graph test run 48128809552 failed all five graph tests due to the
node helper's conflicting kind argument. Rename its parameter to node_type,
preserving the record kind metadata.

Semantic links are a separate layer over a pinned frozen retrieval corpus.
Five explicit types: explains, example_of, prerequisite_for, contrasts_with,
related_to. The last two are symmetric. The bundle format
aha-semantic-links-v1 requires corpus_id and a links array. Each link needs
id, from and to (retrieval record IDs), relation, approved=true, reviewer,
rationale and evidence: one exact quote from each endpoint, with record_id,
start/end character offsets and SHA-256 of its normalized text. Reviewers
must establish the actual relationship; exact quotes do not prove it.
Unapproved links, stale corpus or text, missing endpoints, unknown relation
types and duplicate links are rejected. No inference of new links from paths.
The graph opens only the verified retrieval index, not held-out exam files.

```
python knowledge/semantic_links.py CORPUS CORPUS_SHA LINK_BUNDLE.json --record RECORD_ID
```

Seven synthetic tests cover link review, source spans, provenance, direction,
symmetry, stale bundles and no transitive inference. No actual project
relations approved or imported. UI and automatic candidate discovery remain
future steps. Keep reviewed bundles private until redistribution is approved.
