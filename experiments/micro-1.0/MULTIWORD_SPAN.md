# AHA AI 4.9.6 — multiword source extraction

4.9.5 run 48246966498 completed both experiments successfully.
50,305 parameters; both seeds 192/240 exact and 24/48 complete
contrast pairs. Both only 48/96 answerable questions, and both
144/144 missing or conflicting cases. Seed 43 returned 23 wrong
non-null spans (71 returned vs 48 correct); exact source substring
identity is therefore not semantic correctness.

Fresh synthetic experiment: 960 train, 240 validation, 240 test.
Three source sentences including an irrelevant distractor in varied
position. Unseen names, label phrases, and template combinations;
one-, two-, three-word answers balanced in the 96 answerable test
cases (32 each). Five case types and swapped answer pairs. Explicit
person/attribute question parser and exact lexical match features
support the learned span scorer. Every contiguous 1–3 word interval
within a sentence is a candidate; gold offsets are supervision only.
A shared neural convolutional reader learns span boundaries, with
one null option per sentence. One non-null sentence yields its
original contiguous source substring; zero or multiple selections
abstain. Missing source abstention is deterministic. This is not
a generative model or a general parser. Complex sentences remain
restricted fictional templates; no negation or coreference evaluation.

Two fixed seeds, 600 steps, select by validation cross-entropy only.
Report exact answers with offsets, per-answer-length performance,
per-sentence decisions, missing/conflict cases and complete contrast
pairs. Five tests. No weights published, no default change, no real
data or production deployment. Results pending; new scores are not
directly comparable to the earlier single-word benchmark.
