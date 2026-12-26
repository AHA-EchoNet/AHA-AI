# Academy 10.1 — lexical meaning and contextual support

22 lexemes with two senses each, four authored examples per sense.
The first example is a support, never a target query. The remaining
three per sense form contrast pairs. Split by lexeme: 12 training,
four validation, six test. The held-out words are disjoint within this
experiment; some occur in earlier Academy diagnostic material. No previous
weights are loaded. Three equal-update arms: with support, without support,
and with query passage omitted. Compare each with its inference ablations
and the same-seed initialization. The support examples are identical for
both sides of a pair; they cannot alone resolve the query. Validation
loss selects checkpoints. A shared train-only tokenizer is used.

These are authored modern Norwegian examples, not dictionary quotations
or independently verified glosses. Historical readings must continue to
use academy_semantic_contrast.review_routes and its pending source-review
workflow. No authentic corpus training or rights approval. No blind
benchmark and no production deployment. The six-skill 10.0 experiment is
separate; no claim that its learning transfers to the lexical model.
