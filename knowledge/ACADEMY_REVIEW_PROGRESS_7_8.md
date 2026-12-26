# Academy 7.8 — review progress before training

Use the private review queue, rights registry and independent holdout
review already described in ACADEMY_ACCEPTANCE_7_7.md. Before freezing
a corpus, a qualified operator can now inspect aggregate review progress:

```sh
python knowledge/academy_review_progress.py ARKIV PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/holdout.json PRIVAT/holdout-review.json --confirm-local-review
```

The command rebuilds the inventory and holdout from original archives,
checks speech metadata and archive revisions, reconciles every individual
decision, checks rights register membership and current dates, replays
the risk audit, and verifies independent evaluation attestations against
recorded training/rights reviewers. It emits counts by train/validation
and source, remaining record/group minima, pending items with recorded
current full rights, and counts of blocked accepted items. Red risk,
missing warning rationale, noncurrent rights, mismatched rights basis
and normalized duplicate accepted passages block the advisory ready
count. The counts are not disjoint across blocker categories.

The count "recorded_ready" is advisory and does not replace package
normalization, full export, package replay, independent verification or
explicit training authorization. It cannot establish consent or legal
truth, nor automatically approve other passages in the same work.
The separate independent holdout verifier fails closed on malformed or
expired accepted evaluation decisions. No text, locators, reviewer
names, digests or rights evidence are printed. Keep local review
documents private. No output file, tokenizer, model or corpus is created.

The earlier measured inventory had 410 pilot candidates including a
priority subset of 100 train and 20 validation, and 107 independent
holdout candidates. None are approved merely by being in these sets.
Priority and group targets are planning numbers, not a guarantee that
all candidates will meet individual review requirements. The new
regression tests use fictional records and attestations. The actual
review files must be prepared and completed by qualified humans
before this tool can report actual local progress.
