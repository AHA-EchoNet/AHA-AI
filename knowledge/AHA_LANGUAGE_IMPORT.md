# AHA Language 0.6 candidate

Source checked: EchoNetAHA/AHA-EchoNet at 11ecfd1d73d765bdf0b563867d28d46390ed65ab, knowledge/sprakbibliotek/intake.nb.json (blob 838d104c886198a77b08120b2b23875409cca8e7). 1170 entries: 650 source-checked meanings with a verified HTTPS source, 520 candidates, 137 editorial meaning groups.

This adapter imports reviewed monolingual definitions only. Existing bilingual translation normalization is unchanged. Etymology, examples, meaning groups and other lexical metadata are not imported by this version. Source-check status is not a training license.

From knowledge/:
```
python -m unittest -v
python aha_language.py source.json review.json --out reviewed.jsonl
python knowledge.py build reviewed.jsonl --out run-004
```

Review JSON requires sha256 of exact input bytes, revision, path (knowledge/sprakbibliotek/intake.nb.json), entries (object keyed by sp-NNNNN entry IDs). Each decision requires training_approved, redistribution_approved, public_content (true), rights, reviewer, group_id and nonempty canonical_fact_ids. Only explicitly reviewed and source-checked entries may pass. The reviewer must verify the source revision, licensing, sensitive usage and canonical fact grouping across datasets. Verified external source URLs are retained in the raw export origin; current build retains the pinned register URL and revision, but not origin. No actual dictionary content is copied here and no new model is trained.
