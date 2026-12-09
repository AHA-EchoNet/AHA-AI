# AHA AI 4.7 — fixed scaling protocol

4.6 bridge tests passed in runs 48162437776 and 48162422018. All six
4.5 runs passed. This new experiment compares two random-initialized
Micro widths, 128 and 256, same 4 layers, 4 heads and 256-token context.
Four fixed runs: two seeds (42,43) per width, 400 steps, batch 8, AdamW
0.001, answer-only target, same sample sequence within seed. Trailing
pad columns are trimmed for both arms to reduce CPU cost, not targets.
Existing default answer training remains unchanged.

Synthetic mixed corpus: 336 grammar, 576 syntax-v2, 192 dialogue rows
(1104 total, expected 744 train / 180 validation / 180 test). Group
and canonical fact separation via freeze_corpus; tokenizer train-only.
Checkpoints selected exclusively by validation answer loss. Only after
training, evaluate fixed held-out test questions with greedy exact
match and a 32-token generation cap; compare all four runs, never select
the winning checkpoint using test scores. Test set is synthetic and
templates are already known, so not an independent production exam.
No public weights, default model change, approved real training corpus
or quality guarantee. Three comparison-protocol unit tests; four CI
training jobs plus aggregate comparison; results pending.
