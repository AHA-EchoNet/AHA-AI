# AHA Training Academy 4.6 — independent evaluation candidates

Generate a private, unapproved candidate inventory from the pinned archives:

```sh
python knowledge/pilot_holdout.py ARKIV --private-holdout PRIVAT/evaluering.json
```

Use an existing private folder outside Git and a new file name. This output
contains original passages and must stay private. Stdout emits counts only.
The existing training/validation pilot selection is unchanged.

## Candidate isolation

- Literature: same author grouping as the existing pilot, but only groups
  assigned to test by the stable split function.
- Municipal texts: same document grouping, also test only.
- Speech: deferred until speaker identity across recordings is checked against
  the whole pilot, not merely recording group membership.
- Screen for exact normalized-word matches and shared sequences of eight
  consecutive normalized tokens against the entire train/validation pilot,
  including rejected and pending items. Apply the same filter within the
  selected holdout. This is a conservative lexical check, not a semantic
  plagiarism or factual-overlap detector.
- Target up to 60 candidates per source and six per group; round robin across
  groups. Actual counts may be lower. This is a deterministic candidate
  selection, not a statistically representative sample.
- Require a recognized Bokmål metadata hint and no existing privacy/quality
  flags. This does not verify language, rights or privacy.
- Bind the candidate file to archive revisions and the complete pilot
  inventory fingerprint. The command does not approve any evaluation item.

Before releasing a final test set, independently review all rights, privacy,
language and passage quality. Check author aliases, related municipal
documents, cross-source factual overlaps and any future training additions.
The candidate format intentionally cannot be passed to the existing pilot
export or the production trainer. Keep the final evaluation set away from
training, tokenizer fitting, model selection and prompt tuning.

## Paired model-loss accounting

The paired_losses helper checks that baseline and candidate score exactly
the same evaluation IDs, with the same positive token counts, no duplicate
rows, and finite nonnegative negative-log-likelihood sums. It reports
token-weighted mean NLL and its difference. This is an accounting utility
tested on synthetic numbers, not a model execution or verified benchmark.
Use identical tokenizer, scoring masks and context/truncation policy for
both models; equal token counts alone cannot prove this. Lower NLL does
not establish factual accuracy, grammatical proficiency or production
readiness. Final evaluation should also include independently reviewed
language and factual tasks.

No authentic holdout has been generated or approved by the code change.
No model has been trained or evaluated on authentic material. Production
still requires the existing held-out quiz/fact-ID requirements.

```sh
cd knowledge
python -m unittest test_pilot_holdout -v
```
