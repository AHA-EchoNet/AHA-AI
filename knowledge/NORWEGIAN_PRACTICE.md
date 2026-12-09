# AHA Micro 1.3 — expanded synthetic Norwegian practice

The previous tiny demo had 7 training records, 2 validation records and 2 exam questions. Run 48053257528 passed the code tests but answered 0/2 questions correctly; both outputs were empty.

This new development fixture generates 480 records: 288 sentence examples and 192 text-extraction questions, from 12 distinct template families with eight variations each. Whole families are isolated: 320 training, 80 validation, 80 test records, including 32 test questions. Names and situations are fictional. This is not a natural Norwegian corpus, a knowledge benchmark, or a rights-cleared export of the AHA source repositories. The generated source URLs intentionally use example.invalid; the corpus builder rejects it in production mode.

From repository root:
```
python knowledge/norwegian_practice.py --out /tmp/aha-practice.jsonl
python knowledge/freeze_corpus.py freeze /tmp/aha-practice.jsonl --out /tmp/aha-practice-corpus --demo
python knowledge/aha_tokenizer.py fit /tmp/aha-practice-corpus --out /tmp/aha-practice-tokenizer.json --vocab 512 --allow-demo
python experiments/micro-1.0/train.py /tmp/aha-practice-corpus /tmp/aha-practice-tokenizer.json --out /tmp/aha-practice-run --steps 150 --batch 8 --allow-demo
```

The expanded CI run tests the existing small model, not an architectural change. Test questions assess extraction from text given in the prompt; they cannot establish factual recall or grammatical proficiency. Results are development diagnostics, not independent final benchmark results. Do not use them for real-world claims. Training on actual AHA content remains dependent on source and rights review.
