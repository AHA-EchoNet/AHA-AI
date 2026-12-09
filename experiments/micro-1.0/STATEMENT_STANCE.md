# AHA AI 4.9.7 — statement stance and explicit correction

4.9.6 run 48247237839 completed both experiments. Seed 42 192/240,
24/48 complete pairs; seed 43 144/240, 0/48 complete pairs. Answerable
counts 48/96 and 8/96. Conflict cases 48/48 and 40/48. Multiword
reading is not reliable; no checkpoint promotion.

A separate synthetic statement classifier estimates six labels:
irrelevant, affirmed, denied, uncertain, explicit affirmative correction,
explicit negative correction. A restricted question parser supplies
person, attribute and value; exact lexical indicators and learned
character features feed a convolutional classifier. Raw source sentences
are unmarked. A deterministic aggregator preserves exact sentence
offsets and distinguishes supported, refuted, conflict and unknown.
Only a predicted explicit correction supersedes earlier active
assertions in the artificial single-source chronological protocol.
A later ordinary statement does not automatically win; an uncertain
statement does not constitute proof of either polarity. No source
means unknown by rule. This does not verify real-world truth or
establish correction authority in genuine documents.

Fresh synthetic dataset: 1920 train, 480 validation and 480 test;
ten scenarios with 48 test questions each. Disjoint names, values
and wording templates. Same stance vocabulary across splits, with
explicit correction marker retained. Two fixed seeds, 600 steps,
checkpoint chosen by validation sentence cross-entropy. Report
sentence classification and end-result accuracy separately, by case
type. Five unit tests. No model promotion, real data, publication
or chat integration. This experiment is not a direct comparison to
4.9.6 extraction; general negation scope, indirect speech and
unannotated correction authority remain unsolved.
