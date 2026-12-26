# Academy 5.9 — authentic candidate review and independent evaluation

The three-source probe 49016881384 measured 410 unchanged pilot items and
85 priority candidates (65 train, 20 validation). Speech and municipal
targets were met; only five matched literary training candidates were
present in the combined inventory. The new literary training reserve
prioritizes other existing train entries without changing the original
inventory, author group assignment or split. Reserve works still require
individual title/edition, language, rights and privacy review. No new
permission or training approval follows from priority selection.

## Prepare private evaluation material

```sh
python knowledge/pilot_holdout.py ARKIV --private-holdout PRIVAT/holdout.json
python knowledge/pilot_holdout_review.py ARKIV PRIVAT/holdout.json --prepare-review PRIVAT/holdout-review.json
```

An independent reviewer records individual decisions, evaluation-use rights
and evidence, privacy, quality, language, identity and independence checks.
Never use held-out items for tokenizer fitting, training or model selection.
Speech remains excluded from the independent test set; metadata speaker
isolation in train/validation does not establish isolation from new speakers.
The private review receipt has engineering minima of 20 approved records,
three groups and two sources. These are not a claim of statistical adequacy.
If the archive lacks suitable candidates, the gate stays blocked.

```sh
python knowledge/pilot_holdout_review.py ARKIV PRIVAT/holdout.json --verify-review PRIVAT/holdout-review.json --training-review PRIVAT/vurdert.json --private-receipt PRIVAT/holdout-receipt.json
```

The command rebuilds the candidate plan from the original archives and
reconciles the training review. Recorded reviewer names must differ from
the accepted training reviewers; this is only a consistency check, not
verification of actual identity or independence. Evidence must be inspected
by a qualified reviewer. The receipt is not automatic training authorization.

Existing corpus freeze and training-plan tools remain unchanged. They need
individually approved passages and rights attestations before a tokenizer
is fitted. The synthetic runner still refuses authentic material. A future
authentic runner must revalidate the package and independent evaluation,
not rely on an editable JSON approval flag or on aggregate CI counts.

All original text, indices, receipts and reviewer evidence stay in private
local folders outside Git. The public aggregate probe exports no records.
