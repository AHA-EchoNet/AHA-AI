# AHA Training Academy 4.0 — advisory quality audit

Run locally from the repository root with the existing pinned pilot archives:

```sh
python knowledge/pilot_quality_audit.py ARKIV
python knowledge/pilot_quality_audit.py ARKIV --private-report PRIVAT/quality.json
```

PRIVAT must be an existing private directory outside Git. Use a fresh file name.
The optional report is private even though it contains hashes, not passages.
The terminal emits aggregate counts only. Never upload private reports.

| Level | Interpretation |
| --- | --- |
| Green | No implemented rule triggered; not approved |
| Yellow | Linguistic or technical warning, or possible within-split duplication |
| Red | Privacy warning, integrity failure, or cross-split/group conflict |

The audit independently recomputes existing privacy and quality flags, checks
digest and split consistency, and compares normalized sequences of at least
eight words. It preserves original rows and never approves, exports, or trains.
A red label is a recommendation to hold the record for remediation, not a
replacement for the independent export gate. Unknown language is not proof
of non-Bokmål. Historical and literary language should receive human review.

The current scope is the selected pilot from pilot_triage.collect, not the
entire archive inventory. The collector already excludes some flagged material.
This report cannot characterize those excluded passages. Rules are heuristic;
absence of a warning is not a privacy, copyright or grammatical clearance.
The browser's existing priority display remains separate; no new browser
dependency is introduced. The private decisions and export tools remain unchanged.

Run the synthetic regression suite:

```sh
cd knowledge
python -m unittest test_pilot_quality_audit -v
```

Before expanding beyond the pilot: measure false positives and false negatives
against human-reviewed, source-stratified examples; resolve rights at the source
level; retain group-separated validation; design streaming archive inventory
and bounded duplicate indexing. Do not publish authentic passages in CI.
