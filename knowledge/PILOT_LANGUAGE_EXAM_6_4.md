# Academy 6.4 — six-dimension language diagnostic

Separate from the predictive-loss exam, this private binary-choice diagnostic
uses human-authored questions linked to individually approved holdout
passages. It does not generate questions automatically or train the model.

| Dimension | What a reviewer should ask |
| --- | --- |
| vocabulary | Meaning of a particular word or expression in the passage |
| grammar | Inflection, agreement, tense or grammatical form |
| syntax | Sentence structure, constituent order or clause relationship |
| reference | Antecedent of a pronoun or other referring expression |
| context | Interpretation that depends on surrounding sentences |
| meaning | Entailment, implication or paraphrase supported by the passage |

A private JSON document has format aha-private-language-exam-v1,
holdout_plan_sha256 and holdout_review_sha256 (from the verified handoff),
and tasks. Each task has id, holdout_id, dimension, question, options (two
distinct strings), correct (zero-based index), evidence_quote (exact text
from the approved passage), rationale, reviewer, reviewed_on (ISO date),
and reviewed (true only after individual review). The reviewer must confirm
one unambiguous correct choice, plausible distractor, actual linguistic
relevance and no answer leakage or training overlap. The software validates
structure and evidence membership, not these substantive judgments.

Minimum coverage: three tasks and two source groups per dimension, 18
tasks overall. This is an engineering floor, not a representative exam.
Freeze the document fingerprint before opening the final model exam. Use
an independently reviewed task file, outside Git, and the previously pinned
completed checkpoint. The fingerprint is the SHA-256 of canonical sorted-key
UTF-8 JSON with compact separators and ensure_ascii=False.

```sh
python experiments/micro-1.0/authentic_language_exam.py ARKIV PRIVAT/pakke PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/holdout.json PRIVAT/holdout-review.json PRIVAT/run-1 PRIVAT/tasks.json PRIVAT/language-exam.json --checkpoint-sha EXPECTED_CHECKPOINT --task-sha EXPECTED_TASKS --confirm-final-diagnostic
```

The evaluator checks the same original evidence and validation-selected
weights as the predictive exam. Each task is scored twice, with the
two options reversed. The model must prefer the same semantic answer in
both orders. Ties, order-sensitive choices and inputs exceeding the context
window are abstentions, counted in the denominator as noncorrect answers.
No truncation, gold answer, rationale or reviewer metadata is sent to the
model. Single-token A/B labels are compared by next-token logits; this
tests prompted binary discrimination, not open-ended comprehension.
A 128-token model may abstain on many longer passages; this is reported,
not hidden or fixed by changing the exam after scoring.

Reports contain counts and accuracies by dimension, no source excerpts or
per-item answer keys. CI tests use fictional fixtures only. No authentic
questions have been individually authored/reviewed for this diagnostic,
no authentic training has started, and no authentic scores are available.
Never use final diagnostic results to tune or select a model.
