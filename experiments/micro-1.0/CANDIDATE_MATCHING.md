# AHA AI 4.9.4 — separate candidate answerability

4.9.3 knowledge tests passed (48246146881). 4.9.1's generator collapsed
to always unknown in both seeds, 0/96 answerable. This is a separate
extractive matching experiment, not a modification of Micro's decoder.
Structured entity and field in the query and two annotated candidate
value spans are provided by the synthetic fixture. The model receives
candidate sentences, not candidate entity/field metadata. A shared
learned character-ngram lexical encoder and small scoring network
estimate each candidate match independently. A fixed 0.5 threshold
requires exactly one match; zero or multiple matches abstain. Output is
the original candidate value, not generated prose. Empty source abstains
by rule, not a learned ability. Same architecture as a candidate ranker,
not an autonomous general language model or full-text parser.

960 training, 240 validation and 240 fresh test questions. All names
and source templates are disjoint between training and test. Five
categories, 48 test cases each: two answerable positions, missing person,
missing field, conflicting matches. 48 complete swapped-value pairs.
600 steps, two fixed seeds 42/43, select by validation candidate BCE.
Report per-kind exact answer, answerability, candidate classification,
complete pairs and separately rule-based empty-source abstention.
The corpus intentionally uses short explicit sentences and annotated
values, so results cannot be generalized to arbitrary source texts,
negation, coreference or real-world domain expertise. No weights or
real source content published; no change to default model. Four new
unit tests and two CI experiments. Next: compare measured results and
evaluate unannotated evidence extraction if justified.
