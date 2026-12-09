# AHA Training 0.8 candidate

The freeze tool packages reviewed JSONL exports from the existing adapters. It does not run a model or authorize new source content.

From knowledge/:
```
python -m unittest discover -v
python freeze_corpus.py freeze examples/demo.jsonl --out /tmp/aha-demo-001 --demo
python freeze_corpus.py verify /tmp/aha-demo-001
```

For reviewed real inputs omit --demo and supply approved exports. All three splits must contain records; production additionally requires canonical fact IDs on every input, non-.invalid HTTPS sources, and held-out quiz questions. Human review of actual rights, grouping, near duplicates and source origin remains mandatory. These checks are not legal verification.

The package contains trainer/train.jsonl and trainer/validation.jsonl; evaluation/test.jsonl and evaluation/exam.jsonl; retrieval/search.jsonl. Mount only trainer/ for training. Validation must not update model weights or tokenizer vocabulary. The final test directory is never a training input. The manifest contains source-byte hashes, record counts, group counts, character totals, category counts and output-byte hashes. The corpus ID is the SHA-256 of the manifest. The verifier detects accidental changes, not malicious replacement of both manifest and checksums. Save the corpus ID in a trusted experiment log. Directory separation is organizational, not access control. Use separate permissions for evaluation files. Keep real datasets and checkpoints out of the public repository unless explicitly approved.

The demo consists of 12 synthetic records and is unsuitable for useful model training. This release does not import production content or train a model. Next: a train-only tokenizer with held-out round-trip evaluation.
