# AHA AI 4.9.8 — controlled reference resolution

4.9.7 run 48248862265 completed both experiments successfully.
Seed 42 168/480 (35%), seed 43 144/480 (30%). Affirmative
corrections 0/48 in both. No promotion. All seven 4.9.6
technical runs succeeded.

New experiment compares a transparent grammatical baseline and
a learned lexical classifier on the same synthetic task. Explicit
fictional lists contain two noun phrases; questions ask which
entry han, hun, den, det, de, den første or den andre refers to
under the declared inventory convention. No arbitrary discourse,
personal gender inference or implicit recency heuristic. Baseline
uses a predeclared noun-class lexicon including held-out nouns
and therefore has extra grammatical information. Learned model
receives only hashed noun features, positions and reference token,
not noun classes or gold labels. The comparison is diagnostic,
not a fair claim about relative model intelligence. The controlled
parser supports explicit list forms only; unknown constructions
or absent/ambiguous antecedents abstain. All returned candidate
spans refer to exact original text and do not verify truth.

720 train, 240 validation, 240 test. Six categories of 40 test
cases each, including first/second unique matches, same-class
ambiguity, missing antecedent and explicit ordinal references.
40 swapped-position pairs. Noun vocabulary and list wordings
disjoint across train/test; parser understands all declared
templates, so the learned classifier is not learning free-text
syntax. Some synthetic items can recur within a split; counts
are generated cases, not unique natural passages. Two seeds,
400 steps, validation cross-entropy selection. Report baseline,
learned performance, false resolutions and paired results.
Five new tests and two CI jobs. No real training data, weights,
general coreference capability or production promotion.
Next: connect only sufficiently verified, restricted reference
and evidence mechanisms to a private experimental reading flow.
