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

## Fagverk proposal preflight (8.1)

The existing source_review prepare/import workflow remains the only Fagverk
source admission route. A private editorial proposal is not a source review,
a rights clearance, or a semantic link approval. Prepare against a real
reviewed corpus only, after its source review and freeze gates have passed:

```
python knowledge/semantic_links.py CORPUS CORPUS_SHA PRIVATE_PROPOSALS.json --prepare-fagverk --out PRIVATE/preflight.json
```

The proposal packet is the existing private pair report: status
review_proposals_only, approved=false, full source_revision and pairs.
Each pair has two titles and exact Fagverk concept endpoints (path,
record_key, source_revision, text sha256), classification, rationale_proposal,
source_urls, review_note and approved=false. Only explicit contrast_candidate
rows are considered. Other classifications remain held, even if their exact
source content is present. The output is owner-only, non-overwriting and
never printed. It identifies exact normalized source citation URL/revision
and concept origin, complete text digest and title, including preserved
deduplicated citations. Ambiguity, missing/held-out records, changes and
collapsed endpoints remain unresolved. It never reads the evaluation split,
fakes source approvals, chooses a relation by text similarity or modifies a
frozen corpus. A pending bundle contains only eligible links with approved
false and blank reviewer; the ordinary validator rejects those links.
A qualified reviewer must separately assess the definitions, the proposed
relationship and referenced sources, the right to disclose the rationale,
and the exact evidence span before explicitly approving a link in the
existing bundle format. No automatic promotion or runtime activation.

Optional rationale_source_urls are preserved by the existing link validator
and displayed separately from the original endpoint citations in the local
synthetic web conversation. They are attributed references, not fetched or
independently proven facts. They are part of the existing contrast replay
fingerprint. No reviewed production corpus or approved real relation bundle
was found in the examined repository; no real data has been admitted.
