# AHA Training Academy 4.4 — private rights register

Prepare from the original local pinned archives:

```sh
python knowledge/pilot_rights_registry.py prepare ARKIV --private-register PRIVAT/rettigheter.json
```

The private register binds the source archive SHA-256, exact pilot inventory,
document/recording-group locator and every member passage digest. Literary
works are distinguished by XML path, not author alone. Speech source-file
groups are only candidate scopes; evidence must cover every listed segment
and all applicable rights/consent. Municipal documents are separate scopes.
Grouped literary works excluded by the pilot remain excluded. New revisions
or altered scope memberships require a fresh register and review.

Every scope begins pending. A qualified human records separate permission
states (pending, granted or denied) for training, redistribution and public
content. A non-pending attestation needs a basis, reviewer, HTTPS evidence
reference, SHA-256 of the evidence, review date and optional expiry date.
The program checks structure and consistency only; it does not download,
authenticate or interpret evidence or establish legal permission. Do not use
a catalogue licence alone to infer permission for all underlying works.
Do not record granted unless the evidence covers the intended uses and
every listed passage. Keep supporting documents and original register private.

Verify against the original archive and existing individually reviewed file:

```sh
python knowledge/pilot_rights_registry.py verify ARKIV PRIVAT/rettigheter.json --review PRIVAT/vurdert.json --private-receipt PRIVAT/rettighetskontroll.json
```

The receipt links each accepted passage to a scope and its decision digest.
The rights basis in each accepted review must match the scope attestation.
Pending, partial, denied or expired permissions cannot pass this check.
A recorded grant does not approve any individual passage or verify privacy.
Private files may contain sensitive metadata, even without original text.

The pilot export CLI now requires the register:

```sh
python knowledge/pilot_export.py ARKIV PRIVAT/vurdert.json --rights-register PRIVAT/rettigheter.json --out PRIVAT/pilot.jsonl --confirm-public-content
```

Use new filenames and an existing private folder outside Git. The CLI checks
the rights register in addition to the original individual reconciliation
and public-content confirmation. The legacy Python export() function remains
for compatibility; production callers must use export_registered().
No automatic rights clearance or new training occurs. This gate is specific
to the pilot CLI, not every other historical importer.

The archive hashes are computed in bounded chunks before and after collection;
this adds local I/O and is not yet a full-archive scalable workflow. No authentic
permissions have been entered by this change. Test using synthetic fixtures:

```sh
cd knowledge
python -m unittest test_pilot_rights_registry test_pilot_export -v
```
