# Academy 9.2 — comparison and dialectical examination

Evaluate one to six proposals against the same rebuilt synthesis context.
For each proposal compare against up to eight earlier insights, then compare
each unordered pair (maximum 15 pairs). Verify fingerprints and recompute
the 9.1 structural assessment before comparison.

The lexical baseline detects normalized token repetition, computes Jaccard
overlap of content-word sets, and flags different negation counts when words
overlap. It is not a semantic entailment or contradiction detector, and may
miss paraphrases or flag irrelevant negations. No proposal is ranked as the
best insight. No automatic quality approval, factual verification, novelty
certification or canonical writes occur.

The 12 constructed dialectical judgment exercises cover repetition,
paraphrase, extension, qualification, contradiction, synthesis, uncertainty,
source fidelity, alternatives, preservation and productive questions.
They complement the existing 16 semantic exercises. Separate answer keys
support grading submitted responses, not evaluation of a real model or a
blind benchmark. No real model is called in this version.

```python
from academy_insight_evaluation import evaluate, summary
report = evaluate(state, event_id, worksheet, [proposal_a, proposal_b])
from academy_dialectical_exam import build, grade
bank = build()
```

All tests use constructed fixtures; no private passages or proposal texts
are emitted by aggregate summaries. The next step is independent semantic
evaluation and a verified local model adapter, with a genuinely held-out
exam before claims about model learning.
