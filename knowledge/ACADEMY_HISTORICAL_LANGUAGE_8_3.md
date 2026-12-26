# Academy 8.3 — historical spelling study

The combined three-archive review inventory has 410 candidates. The
modern review lanes contain 248 train and 46 validation candidates,
including 51 stronger lexical-signal cases overall. These are not
approved passages. No training thresholds are satisfied by counting
unreviewed candidates as accepted.

Historical spelling is a separate study path. The original literary
worksheet is rebuilt from the pinned archive and the same mixed pilot
priority inventory. To prepare a local historical study:

```sh
python knowledge/academy_literary_worksheet.py ARKIV --private-historical-study PRIVAT/historisk-norsk.json
```

The study retains the original passage, archive/member/passage hashes,
ordinal, group and split. A small inspectable list of 12 spelling
correspondences identifies exact whole-word spans and proposes a modern
spelling for review. Repeated occurrences retain separate locations.
Offsets are Python Unicode code-point offsets into the unmodified text.
Candidates can be ambiguous by context. A spelling correspondence is
not an equivalent translation or meaning judgment; meanings,
explanations, evidence and human review fields remain blank/pending.
No annotated source is admitted to the modern pilot. This is a study
worksheet, not an enforcement gate, translation engine or training
format. Actual reviewed glosses, edition checks and usage permissions
are still required before educational use or training.

Public CI runs only the standalone literary priority probe, reporting
aggregate prompt and passage counts; its selected records may differ
from the mixed inventory. The full local worksheet stays outside Git.
No authentic training or human approval is performed by this change.
