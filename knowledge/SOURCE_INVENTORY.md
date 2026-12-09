# AHA AI 2.2 — source inventory, 2026-12-08

See inventory-2026-12-08.json for pinned revisions and exact file totals. The
three recursive Git trees returned truncated=false. Count includes manifests,
archives and potentially generated duplicates; file counts and byte totals are
not unique records, words, tokens, or evidence of import readiness. No source
text is included. The two language registers were inspected separately:
650 of 1170 dictionary entries have source-checked status and at least one
verified HTTPS source; 520 are candidates. The idiom register has 1005 entries,
all marked draft. The latter has no import adapter yet. Do not treat editorial
interpretations or cultural hypotheses as verified facts.

Reproduce file counts with a complete local Git tree JSON obtained at the
pinned tree SHA:
```
python knowledge/source_inventory.py tree.json --repo Paradispartiet/History-Go --revision FULL_COMMIT_SHA --out /tmp/inventory.json
```
The caller must establish that the tree SHA belongs to the given revision.
The script refuses incomplete trees and duplicate paths, not unsupported
schemas inside blobs. Next: schema sampling, deduplication, and authorized
record-level source review, then the existing source_review.py batch import.
No real records have been imported or approved. Keep source snapshots private.
