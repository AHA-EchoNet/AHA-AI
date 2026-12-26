# AHA Training Academy 4.5 — private writing pilot package

Create a private package only after the individual review and rights register
have been completed and reconciled with the original local archives:

```sh
python knowledge/pilot_corpus_package.py freeze ARKIV PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/pakke --confirm-public-content
```

Use an existing private parent directory outside Git. The output directory
must not exist. No authentic material is included in the repository.

The package contains train.jsonl, validation.jsonl, evidence.json,
manifest.json and manifest.sha256. Every accepted passage is linked to the
original archive digest, passage digest, individual decision digest, rights
scope and rights decision digest. Trainer-facing rows omit reviewer and rights
metadata. Red risk blocks packaging even if an individual decision says accept;
yellow risk requires a reason. Duplicate accepted texts are rejected. Both
existing splits must contain reviewed records. Nothing is reassigned to test.

Replay against the same original inputs before considering any training:

```sh
python knowledge/pilot_corpus_package.py verify ARKIV PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/pakke
```

Verification rebuilds and compares every package byte, and rechecks rights
expiry as of the current date. This detects modifications relative to the
supplied evidence, not forgery of the original human attestations themselves.
The original evidence, review and package must be preserved privately.
No signatures or external evidence authentication are provided.

This is a two-split writing pilot, not the ordinary aha-corpus-v1 production
format. There is no held-out test set, no reviewed canonical fact inventory,
and no automatic training. The manifest explicitly sets production_ready,
held_out_test_available, rights_independently_verified and training_started
to false. Do not feed the package to the production trainer or fabricate
missing fact IDs or evaluation records.

The included tests use synthetic fixtures only. No authentic texts have been
approved or packaged by the code change. Authentic material requires actual
review and rights evidence, plus independent evaluation before production use.

```sh
cd knowledge
python -m unittest test_pilot_corpus_package -v
```
