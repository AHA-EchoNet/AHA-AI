# Academy 6.7 — authentic dialectical study material

The 6.6 connector audit identified two explicitly trace-typed historical
modules, containing eight sections with 32 analytical paragraphs and 32
claim-linked paragraphs. Analytical material is not eligible for the
existing factual export. This stage preserves the distinction.

## Private worksheet and decision template

```sh
python knowledge/fagverk_dialectical_review.py knowledge/academy-historygo-audit-6.6.json HISTORY_GO_CHECKOUT --private-worksheet PRIVAT/fagverk-analysis.json --private-decisions PRIVAT/fagverk-decisions.json
```

The tool reads exact Git objects from the local checkout and validates the
existing fact adapter before preparing cases. Each case retains its source
revision, path, blob, paragraph positions and hashes. Analytical passages
remain separate from claim-linked evidence candidates. The latter still
require examination of the actual external sources, rights and language.
Signal counts are lexical hints, not semantic judgments.

A reviewer may retain, revise, leave unresolved or withdraw an interpretation.
A revision must distinguish preserved understanding from a proposed change,
state an alternative, explain the reasoning, acknowledge uncertainty and
pose a productive question. Evidence quotes must match exact source spans
and hashes. Retain/revise/withdraw decisions require both analytical and
claim-linked evidence anchors. Six quality dimensions use a 0–2 scale;
a candidate with inadequate source fidelity cannot advance to further review.

```sh
python knowledge/fagverk_dialectical_review.py knowledge/academy-historygo-audit-6.6.json HISTORY_GO_CHECKOUT --verify-decisions PRIVAT/fagverk-decisions.json
```

This is a local worksheet for future reviewed insight experiments, aligned
with the existing insight-bridge emphasis on evidence, alternatives,
scope, preservation, questions and uncertainty. It does not feed authentic
text into the synthetic-only insight-bridge, call a model, update canonical
insights, or produce training approvals. All private files remain outside
Git. Actual independent factual, semantic and rights review is still
required; the checks are structural and do not prove intellectual quality.
