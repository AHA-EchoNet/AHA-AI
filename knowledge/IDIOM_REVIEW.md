# AHA AI 2.3 — expression meaning intake

Pinned register: https://github.com/EchoNetAHA/AHA-EchoNet/blob/ca9567c7f2269aa2647133e1f9a4eed9b45a09bd/knowledge/klisjebibliotek/nb.json

Inspection: 1005 unique entries; 1005 drafts; 706 with at least one verified HTTPS source; 397 with at least one verified HTTPS source explicitly supporting meaning. The source register labels 472 entries metaphorical and 270 context-dependent. These are editorial labels, not proven judgments about every use.

The new idiom adapter adds a seventh import type. It prepares a metadata-only review queue for entries with explicit meaning evidence. Every approval starts false. Draft status blocks export even if a queue is manually approved; first complete editorial review in the canonical register and prepare a new pinned queue. Verified usage alone is not sufficient for meaning. An authorized reviewer must separately approve the exact definition, rights, redistribution and public-content status, and assign canonical fact/group IDs.

Only expression and meaning are exported as language definitions. Critical analysis, alternatives, assessments, cultural hypotheses and origin claims are excluded. This prevents interpretation from being silently taught as fact. Source URLs and entry IDs are retained. No real records are imported or approved by this change. The existing source review batch command supports the new adapter. Training on critical thinking requires separately designed and reviewed analysis exercises.

```
python knowledge/source_review.py prepare SOURCE.json --adapter idiom --repo EchoNetAHA/AHA-EchoNet --revision FULL_COMMIT_SHA --path knowledge/klisjebibliotek/nb.json --out /tmp/idiom-review.json
```
