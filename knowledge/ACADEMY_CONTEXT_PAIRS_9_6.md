# Academy 9.6 — contrastive context diagnostic

Fix the isolated 9.5 test import by loading the ranker (which imports train
and establishes the knowledge path) before importing aha_tokenizer.

Train on 22 synthetic contrast pairs, validate on six and test on 12.
Pairs share an identical question and identical answer alternatives; their
correct answers differ. The passage changes negation, group scope or lexical
meaning. The full-context and passage-omitted arms use the same tokenizer,
seed, architecture, schedules and validation-selection procedure. Removing
the passage produces identical prompts within each pair; therefore no
deterministic passage-free ranker can answer both correctly. Report both-correct
pair accuracy and answer-change counts, as well as individual task accuracy.
The earlier public 28-item Academy exam is a repeated secondary diagnostic.

The held-out families are new for this experiment but share templates with
training. These synthetic results cannot establish general language
understanding or independently validated reasoning. No authentic training
or deployment. The ranker is not a generative language model.
