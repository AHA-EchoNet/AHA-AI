# Academy 8.2 — modern and historical language review lanes

The standalone original-archive probes replayed 48 literary passages,
48 municipal OCR pages and 24 speech transcriptions. They are not the
exact mixed-source inventory. The literary marker analysis found 15
historical-spelling review cases, one mixed-signals case and 32 with
insufficient signals; all 48 lack explicit language metadata.

The new planner works on the complete original mixed-source inventory.
It prioritizes modern Bokmal signal candidates and compatible metadata,
then unresolved language, separate historical/Nynorsk/dialect/mixed
review, and blocked red-risk cases. Each original identity, group, split,
text and individual decision is retained. Neither metadata nor lexical
signals constitute language verification. Candidate threshold coverage is
a planning estimate, not actual approved-record coverage.

To reorder the full private review queue, preserving existing decisions:

```sh
python knowledge/academy_language_review_plan.py ARKIV --private-review PRIVAT/ny-ko.json --previous-review PRIVAT/vurdert.json
```

Omit the previous-review argument only for a fresh pending queue. The
output must be a new private path outside Git. The combined public
archive probe reports aggregate lane counts without exporting source
texts or identifiers. No language, privacy or rights checks are waived.

A historical language curriculum should retain original orthography and
separately reviewed modern glosses; it must not silently rewrite or
relabel originals. This change provides review prioritization, not a
trained historical-language model or an enforcement gate for the
modern pilot. The existing human approval and training gates remain
mandatory. No new authentic training authorization has been recorded.
