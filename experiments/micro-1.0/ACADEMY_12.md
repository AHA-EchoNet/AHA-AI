# Micro 12.0 Norwegian validation

Run academy_micro_12.py with --seed 42 and --seed 73 using CPU PyTorch 2.6.
Seed 42 also reproduces the two fixed 11.4 questions with the original
seven-row chat training recipe at 25 and 150 steps. These prompts are
diagnostics, not a held-out exam. Their source text is in the demo.

The new control and expanded arms share a tokenizer built on fixed prompt
scaffolding, a 3-layer Micro, answer-only loss and uniform skill sampling.
They start from identical weights within each seed. The control trains on
168 grammar examples. Expanded training includes 1346 examples in six
skills. Changing the mix also changes exposure per skill. Neither arm is
an isolated test of model architecture against 11.4.

At 300 and 1000 updates, compare normalized first-answer exact matches on
84 existing grammar validation exercises and 64 new source and follow-up
prompts. The latter hold out name and object combinations, not templates
or vocabulary. Inspect raw samples as well as blank and invalid UTF-8 counts.
The test split is excluded. Synthetic validation cannot certify open chat.
No weights are promoted or installed in the application.

## Transfer comparison

Use --study original to reproduce the first control comparison. The default
transfer run compares expanded (1346) with varied (3234), always from fresh
weights. Every held-out premise is queried for person, color and object with
known and unseen formulations. Count complete triples, not just individual
answers. The known color condition repeats the earlier source task. Do not
sum the two as independent scores. A second probe holds noun and color
constant across four polarity combinations. Count complete groups to expose
constant answers. Equal step budgets do not imply equal examples per skill.

The 11.4 open prompts are deliberately outside the new short-answer tasks.
A correct short label is not evidence of an ability to explain a topic.

## Paraphrase study

Use --study transfer for round two. Round three (default) compares varied
training against the same ten skills sampled with 24 additional question
wordings across three of those skills. The fresh triple was withheld from
both. The earlier diagonal source combinations remain held out. These are
new questions about synthetic premises, not new topics. Different CPU runs
may diverge even at a fixed seed. Compare arms within the same run.
