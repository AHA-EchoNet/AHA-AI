# Knowledge Foundation 1.0

The actual Micro language-to-synthesis transfer run [48891225393](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/48891225393) produced zero structurally valid reflections in sixteen generations. Broad language training improved next-token validation loss but not canonical synthesis. Retain Micro as an experimental baseline; do not promote weights.

## First source-review tranche

The metadata-only inventory and plan pin 102 files (4542612 bytes) in three public repositories at previously inventoried revisions. Counts: language 1, idiom 1, writing 36, place 16, fagverk 16, quiz_sets 16, quiz_cards 16. Selection uses complete Git trees, exact commit/tree/blob IDs, adapter path patterns, and round-robin topic coverage. Academy files with allowed lowercase Markdown names are included; obvious archives/registries excluded. File metadata is not a content/schema/rights assessment. These are not training records.

## Private local workflow

Use authorized local checkouts, with the exact commits available. Never run the real source preflight or import in public CI, never upload the reports or source content. The committed plan contains only public path/blob metadata.

```sh
python knowledge/foundation_preflight.py knowledge/foundation-review-plan-1.0.json \
  --checkout EchoNetAHA/AHA-EchoNet /local/aha \
  --checkout Paradispartiet/Skrivekunstakademiet /local/academy \
  --checkout Paradispartiet/History-Go /local/historygo \
  --out /local-private/foundation-preflight
```

The command checks exact local Git bytes, and calls the existing source adapters without writing source text or approvals. Schema incompatibilities and empty candidates are separated; integrity errors abort the batch. Only ready-plan.json may be passed to the existing private_review_stage.py, with the same checkouts and a new private output path. A named authorized reviewer then makes explicit rights, redistribution, privacy, factual and grouping decisions for individual records. Use source_review.py import only after the required approvals; no automatic training or production activation. Keep all review artifacts and reviewed corpus outside Git and public CI.

Psyko's standalone repository is not in this tranche: its current repository identity, schema, and review adapter must be verified separately. History Go psychology content can appear in the Fagverket metadata sample. No real corpus was parsed or approved in this change. CI tests use synthetic Git blobs only.

## Next gate

Preflight actual local checkouts, review a bounded batch, resolve canonical facts across text and quiz records, then freeze a rights-reviewed corpus. Scale experiments only on authorized data and approved compute budgets.
