# AHA Training Academy 4.7 — writing pilot training preflight

Run only with an already reviewed private package and its original evidence:

```sh
python knowledge/pilot_training_plan.py ARKIV PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/pakke --private-plan PRIVAT/treningsplan.json --private-tokenizer PRIVAT/tokenizer.json
```

Use a private existing directory outside Git and fresh file names. Omit the
optional tokenizer output to obtain a plan even if data thresholds are unmet.
The tokenizer can contain learned byte sequences and is private.

The command replays package verification and rights validity. Minimums are
100 training records in at least 10 groups, and 20 validation records in at
least 3 groups. CPU byte limits are 2 MB and 0.5 MB respectively.
These are engineering thresholds borrowed from the reviewed Micro pilot,
not evidence of statistical adequacy or generalization.

Two existing Micro architectures are supported: small (64 context, width 64,
4 heads, 2 layers) and wide-long (128 context, width 128, 4 heads, 4 layers).
Default: wide-long, 300 steps, batch 4, seed 42, requested vocabulary 512,
validation interval 25, AdamW learning rate 0.001. The plan uses random
initialization and causal next-token prediction with per-document windows.
Configuration, package manifest and exact tokenizer bytes are hashed or
recorded. Only training text is used to fit BPE; validation is used for
round-trip and token/window counts, never fitting.

This is preflight, not a production training adapter. Its tokenizer uses a
distinct private format. The existing reviewed production trainer is unchanged
and will not accept the writing-pilot package. The plan explicitly records
independent_evaluation_approved=false, authentic_training_authorized=false,
training_started=false and production_ready=false.

A synthetic Micro integration test instantiates the existing architecture,
uses the prepared tokenizer, checks window and token counts, and executes
three optimizer steps on fabricated examples. It does not use authentic
archives, save model weights, or establish learning quality. No checkpoint
or authenticated evaluation is produced by this preflight.

Next: independently reviewed holdout, a separate local writing-pilot runner
with reproducible checkpoint bindings, and evaluation before authentic training.

```sh
cd knowledge
python -m unittest test_pilot_training_plan -v
```

The Micro smoke workflow also discovers test_private_pilot_training.py.
