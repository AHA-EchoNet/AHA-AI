# AHA Knowledge Engine 0.3

Standalone, standard-library Python prototype for building reviewed learning datasets for AHA AI. The target repository is AHA-EchoNet/AHA-AI. No production source repository has been imported. The included 12 records are synthetic demonstration fixtures, not extracts from AHA applications. Their example.invalid source is deliberately not a real citation.

## Run

Python 3.10+; no external dependencies.

```
python -m unittest -v
python knowledge.py build examples/demo.jsonl --out run-001
python knowledge.py search run-001/search.jsonl "Akershus festning"
```

Use a fresh output directory for each build. Each input is UTF-8 JSON Lines, one reviewed record per line. See examples/demo.jsonl for the five supported types.

## Mapping plan (not yet connected)

- language: term, translation, target_language, optional example; map AHA vocabulary lists.
- writing: text; map reviewed lessons and original literary examples from Skrivekunstakademiet.
- subject: text; map Fagverket articles.
- place: text; map PlaceCard history/geography prose.
- quiz: question, answer, explanation; map QuizCard and full quizzes. Convert answer indices to text only after validating the source schema.

Required shared fields: id, kind, language, title, group_id, approved (true), public_content (true), source (https URL, revision, rights, reviewer). An authorized human or review process must establish those flags; the program cannot verify actual licensing or detect all personal data. Never ingest account histories, private notes, secrets, or unreviewed third-party content. Pin source revisions before export. Preserve title, source URL, and revision.

Use consistent group_id values across repositories for related records whose reuse would disclose a held-out answer. When a reviewed canonical fact is shared across multiple records, include its exact stable ID in canonical_fact_ids. A record may cite multiple canonical facts. The build refuses to place the same known fact in different groups, even when record text, source and category differ. Unlabelled paraphrases are not detected automatically, and generally related facts are not necessarily duplicates. Stable SHA-256 group splitting aims for 80/10/10 train/validation/test at group level, not an exact percentage. Exact normalized duplicates in one group are removed; cross-group duplicates or ID conflicts fail the build. Near-duplicate detection and human audit of grouping are still needed before serious evaluation.

## Outputs

- train.jsonl: text and quiz examples eligible for training.
- validation.jsonl: held-out tuning records.
- test.jsonl: held-out final evaluation records.
- exam.jsonl: test quiz questions with answer keys; keep separate from training and inference.
- search.jsonl: train-only non-quiz data for an initial lexical retrieval experiment, isolated from held-out data.
- report.json: counts and warnings.

Search ranks exact token overlap and returns the primary `source` plus an `evidence` list. The list retains reviewed origin fields when available: academy passage IDs, line ranges and passage digests; History Go record keys, claim IDs and quiz IDs; dictionary entry IDs and verified links. Unknown origin fields are not exported. Exact duplicates in one group contribute all distinct references and reviewed fact IDs to a single text; cross-group conflicts still fail before any files are written. The frozen package hashes the records with these references, but tokenization and training read only `text`.

Search does not generate text or use embeddings, and is not yet connected to the AHA Micro model. A production search index can include approved published content, but must be evaluated separately from closed-book or held-out retrieval tests.

## Next steps

1. Inspect and pin the actual source file schemas. Implement one read-only adapter per source; no guessed paths or schemas.
2. Review rights, privacy, group consistency, near-duplicates and coverage; freeze and hash a versioned corpus manifest.
3. Train the tokenizer on train data only, then compare the existing 0.2 model with a new model using the same frozen evaluation set. Keep intermediate checkpoints. Do not claim quiz success from the retrieval baseline.
4. Add a distinct closed-book and source-grounded quiz evaluator. Measure factual accuracy and Norwegian language quality before scaling parameters.

The demo deliberately covers all five types and all three splits. It is too small to train a useful model. No new language model was trained in this release.
