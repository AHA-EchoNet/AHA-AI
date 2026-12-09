# AHA AI 3.3 — robustness of syntactic recombination

Verified v1 experiment (run 48148059170): full-text 30/36, answer-only
32/36, main clauses 12/18 vs 17/18, subordinate clauses 18/18 vs 15/18.
This validation result concerns familiar lexical items and unseen pairs,
not general Norwegian understanding. The earlier unseen-lexeme benchmark
was 26/84 and 25/84, respectively.

V2 retains the same subject/verb groups, split assignments and canonical
fact IDs. It doubles the exercises to 576 (432/72/72) with two different
prompt phrasings for each target and variable positions for all four
input items. The old fixed input order is no longer sufficient. Both
objectives train for 300 steps with the same wide-long preset and tokenizer
on the V2 corpus. Two seeds (42,43) independently compare validation results.
The test split stays unused; the new validation has 36 distinct targets,
each with two prompt variants, not 72 independent facts. Report counts
as normalized exact matches, not proof of grammatical competence. A new
workflow runs these four training jobs across two matrix workers. No
change to the default model or browser deployment. No approved real
AHA material imported. The new tests and experiment must still run.
