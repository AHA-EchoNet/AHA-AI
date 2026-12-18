# Academy 8.1 — orthography review routes

The new orthography module adds descriptive prompts to the exact-source
worksheets. It counts distinct whole-word markers of older spelling,
Bokmal, Nynorsk and dialect, without altering the original passage.
Repeated tokens and substrings do not count as additional evidence.
Conflicting markers produce mixed-signals review. The two-form threshold
is a deliberately simple heuristic, not a validated language detector;
dialogue, quotations, archaic variants and OCR errors can confound it.

Routes distinguish historical, Nynorsk, dialect, mixed signals,
Bokmal signals with or without compatible metadata, and insufficient
signals. Every route requires individual human review. No inferred
language is written back to the inventory, no split or priority is
changed, and no passage is automatically approved. In particular, the
48 literary candidates with missing metadata remain unconfirmed.
Do not modernize historical spelling automatically; a future historical
language curriculum should retain original text and separately reviewed
annotations, not train the modern Bokmal pilot on unreviewed variants.

The public source-replay workflows emit only aggregated route and marker
counts; the local worksheets retain private passage-level prompts.
These signals are not evidence of actual proficiency, consent, OCR
accuracy or rights. The existing authentic training gate is unchanged.
