# Academy 5.8 — private visual review room

Use the same pinned archives and existing private folder outside Git:

```sh
python knowledge/pilot_priority.py ARKIV --private-review PRIVAT/ko.json --private-index PRIVAT/indeks.json
```

Open the local pilot_review.html, select ko.json, then select indeks.json.
The planned subset, source and train/validation filters work together.
The sidecar displays machine risk, language prompts, topic and genre signals,
and descriptive word counts. All are advisory and not permission decisions.
The original review schema remains unchanged; downloaded copies remain
compatible with pilot_decisions.py and pilot_rights_registry.py.

To preserve previous decisions when the inventory is unchanged, add
`--previous-review PRIVAT/tidligere.json` and choose two NEW output paths.
The original inventory must reconcile exactly. No prior decisions are carried
over to an altered inventory. If writing one output succeeds and the second
fails, retain it privately and rerun with fresh names; writes are not atomic
across the two files.

The browser checks index coverage, source, split, group, locator and IDs.
This is a consistency check, not a signature or proof of provenance.
The private index contains sensitive locators, hashes and descriptive
profiles; never upload either file or an actual rights register to Git.
The browser has no automatic network import or source-text transmission.
It does not replace offline archive reconciliation or individual rights review.

The combined aggregate probe uses public archives and emits totals only.
It creates neither a review file nor an index. Real archive counts, technical
tests, human decisions and authorized training remain separate milestones.
Physical iPad usability and actual local review are not yet verified.
