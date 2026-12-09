# Source-only answers for AHA

This is a conservative reference tool for the annotated two-sentence Bokmål
format. It reads supported action forms and their negation. It only answers
when exactly one sentence supports the requested action and role, and returns
that sentence as a quote. Ambiguity, unavailable evidence and unsupported
grammar are different outcomes. It never defaults to a model guess.

```sh
python experiments/micro-1.0/role_evidence.py \
  --scene '[p:Alvar] hentet [o:rullen]. [p:Eirin] hentet ikke [o:arkivet].' \
  --question 'Hvem hentet?'
```

In the same source, asking who *didn't* fetch anything returns Eirin. If both
sentences affirm the action, the tool returns `ambiguous` and both quotes,
without choosing an answer. It deliberately rejects indirect speech and
unsupported kinds of negation rather than taking a word match as proof.
A time-limited negative is not an unqualified fact: “Åsa åpnet ikke
esken før pausen” does not support answering Åsa to “Hvem åpnet ikke?”.
When that time limit matters, the tool gives `unsupported` with reason
`time_scope_required`, rather than dropping the qualifier. The current
question grammar does not support explicit time-scoped questions.

## Link a quote to the verified source

```sh
python experiments/micro-1.0/role_source.py FROZEN_CORPUS ANNOTATIONS.json 'Hvem åpnet?'
```

The JSON annotation file has:

- `format`: `aha-role-spans-v1`.
- `corpus_id`: SHA-256 of the exact frozen manifest.
- `record_id`: the exact source record within the retrieval index.
- `text_sha256`: SHA-256 of that record's UTF-8 text.
- `spans`: two person and two object records; each has `role` (`p` or `o`),
  zero-based character offsets `start` inclusive and `end` exclusive, and
  the exact `text` inside the span. These annotations are supplied, not
  discovered automatically.

The command verifies the manifest and retrieval-file checksums and only opens
the existing non-quiz retrieval index, not the trainer splits or held-out
exam. For a supported answer it returns the quote with the source URL,
revision and available source locators. This checks the source version and
what the selected text says, not whether the source is true. Synthetic
sources require `--allow-demo`; no real AHA records have been imported here.

## Use plain text in the supported format

The automatic span recognizer accepts two ordinary, short Bokmål sentences.
It uses explicit lists of common given names, object words and action forms.
It recognizes some short noun phrases (such as `den blå koppen`) and some
fronted objects and time phrases. For unsupported or unclear text it returns
`unsupported`; it does not assume that any capitalized word is a person.
The manual annotation route remains available.

```sh
python experiments/micro-1.0/role_auto.py \
  --scene 'Åsa åpnet esken. Rune åpnet ikke døren.' \
  --question 'Hvem åpnet?'
python experiments/micro-1.0/role_source.py FROZEN_CORPUS EXACT_RECORD_ID 'Hvem åpnet?' \
  --infer-spans --corpus-id EXACT_MANIFEST_SHA256
```

The second command validates the same frozen retrieval record and returns
the same citation fields without an annotation file. Auto-recognition is a
controlled input convenience, not a model that recognizes names and objects
in unrestricted Norwegian.

## What the checks show

The existing synthetic validation set is entirely inside the supported
grammar. This deterministic reference got 128/128 on it; the two saved
extractive model runs got 88/128 and 56/128. This is a rule coverage check on
controlled examples, not a claim of general Norwegian comprehension.
Separate controls cover switched roles, possible spelling variants, negative
questions, ambiguity, unsupported wording, missing evidence, changed records,
and refusal to read held-out data. No model was retrained or replaced.
All 128 of the prior synthetic validation examples also passed after
removing their annotation markers. They use the covered vocabulary and
format; tests separately check that unrecognized names and less direct
wording cause abstention instead of a guess.
