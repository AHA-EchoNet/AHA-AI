# AHA AI 4.9.5 — unmarked word-span reader

4.9.4 run 48246562233 passed both seeds. Actual test results:
seed 42 180/240, 35/48 complete contrast pairs; seed 43 221/240,
43/48 complete contrast pairs. Missing-attribute 14/48 vs 46/48.
Both 48/48 conflict cases. 24,769 parameters. Candidate values were
preannotated, so these results are not general reading comprehension.

This separate experiment removes preannotated candidate value spans
from inference. Source text has no quote delimiters or tags. A bounded
rule-based parser extracts the query's person and attribute, and every
source word becomes a candidate. Character-ngram embedding, query
similarity, sentence summaries and two local convolutions score each
word. Train on exact gold token offsets, with fixed positive weight 6.
Gold spans are never passed to encode(). The fixed 0.5 threshold
requires exactly one selected word, else unknown. Output is the exact
source substring and offset. Missing source abstains by rule.
An incorrect word can still be selected; source substring identity
is not proof of semantic accuracy. No arbitrary query parsing or
multiword answer spans yet.

Fresh synthetic benchmark: 960 training, 240 validation, 240 test,
48 cases each of first, second, missing person, missing field,
conflicting assignments; 48 complete contrast pairs. Names, value
words and sentence templates are disjoint across the train/test split.
Two fixed seeds, 700 steps each, select checkpoint by validation
weighted BCE, no test tuning. Report exact answer plus exact position,
answerability, counterbalanced pairs and grounded substring counts.
No direct improvement claim over 4.9.4 (different task and fixture).
Five new unit tests; CI experiments pending. No production changes,
published weights, real corpus or live chat integration.
