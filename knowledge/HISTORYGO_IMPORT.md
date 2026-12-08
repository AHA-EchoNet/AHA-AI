# History Go quiz adapter — 0.4 candidate

Inspected at History-Go commit af12403f0c73efc2d7f88f6467f8ec7776e3b9c7:

- data/quiz/historie/akershus_festning_sets.json — 56 questions, 56 matching zero-based answers, 56 nonempty knowledge explanations.
- data/quizcards/historie/avisen_tiden_radhusgata_10_quizkort_v1.json — 10 questions, 10 matching zero-based answers, 10 nonempty knowledge explanations.

Only metadata and schema counts are recorded here. No production quiz text is included.

Run from knowledge/:
```
python -m unittest -v
python historygo_quiz.py source.json review.json --out reviewed.jsonl
python knowledge.py build reviewed.jsonl --out run-002
```

Review JSON fields: sha256 (SHA-256 of exact input bytes), revision (40-character commit SHA), path (repository path), layout (sets or cards), questions (object keyed by question id for full quizzes, or card_id:number for cards). Each decision requires training_approved, redistribution_approved, public_content (all true), rights, reviewer, group_id and a nonempty canonical_fact_ids list. Unselected records are not exported. Approval values must come from an authorized review, not the source itself. The adapter validates the digest locally; it does not independently attest the claimed revision or verify legal rights. Keep original reviewed input files and review manifests under appropriate access control. Assign the same groups and fact IDs across equivalent quizzes and articles; knowledge unit IDs are hints, not guaranteed fact identities.

The export preserves original question IDs in origin; the existing build normalizer keeps source URL and revision but does not yet retain origin. No production import, model training or adapter runtime test is claimed in this commit. Tests are synthetic.
