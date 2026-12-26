# Academy 5.4 — literary priority queue

The 5.3 public archive probe found 25 exact basenames, 22 alternative title
matches and 20 combined title/author candidates among 30 catalogued works
(GitHub Actions 49013005559). These are metadata candidates, not verified
editions or author rights determinations.

## Local review

With the original three archives named literature, municipal and speech in
a private folder, run:

```sh
python knowledge/literature_priority.py ARKIV --private-review PRIVAT/priority-review.json
```

Use a fresh output filename outside Git. The result includes **the entire
existing mixed-source pilot inventory**, with a literature priority subset
at the front. It can be opened in pilot_review.html; the original review
schema and reconciliation rules still apply. It does not approve any record
or modify a previous review file. If work on a review is already underway,
preserve those decisions rather than replacing them with a pending queue.

The priority subset targets 40 training and eight validation passages,
round-robin by existing author group, with a cap of eight per author.
Only ungrouped works with title and author metadata matches are eligible.
Red audit flags are excluded from the priority subset, not from the original
review inventory. Yellow records may be included and still require attention.
A shortfall is reported rather than filled by changing split assignments or
relaxing screening. Author aliases and edition identities remain human-review
tasks. No spelling normalization or text rewriting is performed.

The public probe on the pinned literary archive estimates candidate capacity
without loading the other two archives. Its selection may differ from the
mixed-source inventory due to cross-source deduplication and existing quotas.
It is not an exportable corpus. Public CI prints aggregate statistics only;
no raw excerpts, passage IDs or private files are uploaded.

## Remaining conditions

Use the existing rights registry and per-passage review. Confirm exact edition,
source provenance, historical vs modern spelling, permissions for intended uses,
privacy and text quality. Do not promote a catalogue match to an approval.
Independently reviewed evaluation and authentic runner authorization remain
required. No training, model activation or publication has occurred.
