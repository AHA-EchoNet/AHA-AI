# Academy 6.1 — local authentic CPU pilot

**No authentic training has been run or authorized by the development tests.**
The new local entry point is distinct from the synthetic-only entry point.
The CI tests use artificial text and artificial attestations only.

## Preconditions

- Use the exact pinned literature, municipal and speech archives.
- Complete individual training reviews and rights registry attestations.
- Freeze the writing pilot with pilot_corpus_package.py.
- Create a fresh independent holdout with the optional literary language reserve:
  `python knowledge/pilot_holdout.py ARKIV --private-holdout PRIVAT/holdout.json --literary-language-reserve`
- Complete independent evaluation review as described in PILOT_AUTHENTIC_5_9.md.
  Missing literary language metadata is not approval; verify Bokmål and edition
  manually. Existing holdout 4.6 plans need a fresh candidate plan/review.
- Keep archives, review files, package and all outputs private and outside Git.
  A qualified operator must check actual evidence, consent, rights, and reviewer
  independence before authorizing a private run.

## Local execution (after completing those conditions)

```sh
python experiments/micro-1.0/authentic_pilot_run.py ARKIV PRIVAT/pakke PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/holdout.json PRIVAT/holdout-review.json PRIVAT/run-1 --confirm-private-training
```

The command rebuilds the holdout and training package, checks current rights
and evaluation attestations, speaker provenance and isolation, source revisions,
and technical minimum counts before fitting the train-only tokenizer and
starting the shared CPU model engine. The handoff contains only the two
trainer datasets, plan, tokenizer and evidence digests. It does not deliver
independent test passages to the training engine.

Default settings: wide-long, 300 steps, batch 4, seed 42, vocabulary target
512, validation every 25 steps. Best checkpoint is selected only by validation.
A run can be paused with --stop-after and resumed in a new output directory
using --resume and --resume-sha. The evidence, plan, tokenizer and runtime
must match the original run. Outputs remain private, not production artifacts.

The explicit confirmation is a local operator action, not legal verification.
The Python helper functions are not a sandbox or authentication boundary.
Evaluation receipt checks attestations, not their truth. Actual held-out
scoring after model selection is not implemented in this version; a distinct
post-training evaluator is required. No publication or deployment is included.
