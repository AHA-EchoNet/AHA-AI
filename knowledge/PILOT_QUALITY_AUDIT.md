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

## 4.1: descriptive language profiles

The same command now includes a language_profile section in the aggregate and
private reports. Expected register is derived from source (spoken, literary,
administrative), not inferred as a definitive genre. Eleven measurements describe
word counts, lexical variety, longer words, connective and register markers,
immediate repetition, sentence punctuation and dialogue.

Review prompts distinguish historical spelling, possible language variety,
transcription/quoted speech, repetition, dialogue, fragments, administrative
readability and unconfirmed metadata. Lexicons are small and intentionally
heuristic. Counts may be ambiguous (e.g. punctuation in abbreviations and
words shared by Bokmål and Nynorsk). No grammar score, automatic correction,
verified language label or approval is produced. Risk levels from 4.0 are
preserved independently of these descriptive signals. Validate on authentic
human-reviewed passages before using prompts for batch review.

```sh
cd knowledge
python -m unittest test_pilot_quality_audit test_pilot_language_profile -v
```

## 4.2: content index

The same private report now includes content_profile with ten thematic
lexicons, five genre signals and descriptive text complexity. Two distinct
lexical hits are required for a topic candidate. Equal leading scores remain
ambiguous; unsupported passages remain unclassified. Topic and genre counts
can overlap. These signals are not verified semantic classifications.

The LIX-like estimate uses approximate sentence endings and words longer
than six characters. It is withheld for fragments, fewer than 30 words,
or fewer than two estimated sentences. The lower/middle/higher bands are
descriptive thresholds (35 and 50), not CEFR levels or training suitability.
Abbreviations, inflection, polysemy and historical spelling can bias estimates.
No individual passage is rewritten, approved, or exported by this index.

Before using classifications for sampling, evaluate coverage and error rates
on independently human-reviewed examples across all sources, including
ambiguous and unclassified samples. Preserve group-separated validation.

```sh
cd knowledge
python -m unittest test_pilot_quality_audit test_pilot_language_profile test_pilot_content_profile -v
```
