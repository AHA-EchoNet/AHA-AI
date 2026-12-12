# AHA Training Academy 4.3 — batch review and sampling

Create a private plan and a full review queue from the existing pinned pilot:

```sh
python knowledge/pilot_batch_review.py plan ARKIV --private-plan PRIVAT/plan.json --private-review PRIVAT/ko.json
```

Use an existing private directory outside Git and new filenames. Open ko.json
in pilot_review.html. The entire inventory remains in the queue; red items are
placed first, yellow items next, then randomly selected green items, then
remaining green items. The all-items view preserves that ordering. Save the
review locally and assess the plan:

```sh
python knowledge/pilot_batch_review.py assess ARKIV PRIVAT/plan.json PRIVAT/vurdert.json --private-receipt PRIVAT/resultat.json
```

The plan and receipt are private even without original text. The queue itself
contains original passages. Never upload these files to Git or CI. If the
second output of the plan command fails, the first may already exist; use fresh
paths and do not silently overwrite evidence.

## Sample design

- Strata: three sources x two existing splits. Test split is not opened.
- Red and yellow: every item is included in priority review.
- Green: simple random sample without replacement within each nonempty stratum,
  using a newly generated 256-bit seed and pseudorandom HMAC ranking.
- For population N, target D = ceil(0.05 N) defects. Select the smallest n
  with C(N-D,n)/C(N,n) <= 0.05/k, where k is the number of nonempty green strata.
  Bonferroni controls the probability of missing such a defect rate across
  the active strata, under uniform random sampling and accurate review.
- This is a detection design, not a guarantee of zero defects, a confidence
  interval for the complete archive, or validation of classifier accuracy.
  Record and preserve the original plan before review; do not select another
  seed to obtain favorable results. The receipt reports sample rejection or
  incomplete review, not an independently verified defect rate.
- Report source-group coverage descriptively. Sampling is by passage, not by
  author/speaker/document cluster; it does not establish generalization to
  other groups or excluded archive contents.

The plan binds all original metadata and text to a fingerprint and is replayed
against the current pinned inventory before assessment. The original review
schema and independent reconciliation are unchanged. A rejected sample calls
for investigation; a red item marked accepted is reported for follow-up.
A clean sample does not grant approval to unreviewed passages. Rights and
privacy are never inferred from sampling. No bulk approval, export, or training
is performed by this tool. Existing export rules remain separate.

The current pilot is preselected; some flagged material was excluded upstream.
The plan cannot estimate defects among excluded or uncollected passages.
Before full archive use, validate against human-reviewed material, improve
archive ingestion and resource bounds, and establish source-specific rights.

```sh
cd knowledge
python -m unittest test_pilot_batch_review -v
```
