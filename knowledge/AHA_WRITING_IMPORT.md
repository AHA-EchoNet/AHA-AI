# Skrivekunstakademiet 0.7 candidate

Source inspected: Paradispartiet/Skrivekunstakademiet, revision 8b71eed3368d0701064df453442bda86461b1ed0. Six subject directories: writing, rhetoric, journalism, editorial drawing, historical writing, and cliché analysis. The writing teaching file contains 12 numbered lessons and a final project. The writing handbook, reading guide and rhetoric handbook are Markdown files. The initial adapter accepts explicitly selected Markdown passages in the six subject directories; workshop and further-study directories are intentionally excluded pending a separate review.

From knowledge/:
```
python -m unittest discover -v
python aha_writing.py source.md review.json --out reviewed.jsonl
python knowledge.py build reviewed.jsonl --out run-005
```

Review JSON: sha256 of exact source bytes, revision, path, passages (object keyed by a stable lowercase passage identifier). Each decision requires title, start_line and end_line (inclusive, 1-based), passage_sha256 (SHA-256 of selected decoded lines joined with LF, no trailing LF), training_approved, redistribution_approved, public_content (all true), rights, reviewer, group_id and nonempty canonical_fact_ids. Keep related concepts and examples together across sources. Review must distinguish original academy material from quotations, excerpts, external works and project-specific data; public visibility is not a training license. No automatic approval. The source URL includes the reviewed line range and is retained in the built corpus. The raw export retains Markdown formatting; the current shared builder collapses whitespace and does not preserve origin metadata. No production passage is included in this commit.
