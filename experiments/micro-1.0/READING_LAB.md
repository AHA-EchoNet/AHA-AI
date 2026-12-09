# AHA AI 4.9.9 — local reading lab

4.9.8 run 48249425161: both experiments completed. Controlled grammar
baseline 240/240 both runs, learned model 158/240 and 170/240. Unique
pronoun cases 14/80 and 12/80; false resolutions 16/80 and 2/80.
Baseline has the explicit noun-class inventory and declared list forms,
so this is not general discourse comprehension or an equal-input
comparison. All 14 runs from 4.9.7/4.9.8 passed. No neural promotion.

Run the existing local server with --allow-demo --reading-demo (and
optionally --insight-demo-root and model files as documented).
A separate panel offers actual input-driven controlled reference
resolution and the existing two-annotated-clause action reader.
The pure-Python grammar is extracted unchanged from the experiment;
no torch dependency for rule-only reading. User chooses mode and
supplies fictional text and question; examples provided.
Exact request fields only, same-origin, opt-in, demo corpus only.
Unsupported forms, ambiguity and missing evidence never invoke
model generation, retrieval or memory. Reference answers carry
original character offsets; action display quotes remove markup
and are explicitly labeled as such. No factual verification,
persistent storage, canonical writes or external inference.
Reading output is separate from ordinary knowledge chat and the
fixed Insight preview. Clear resets both inputs and outputs.
Tests: four reader tests and one disabled-route HTTP test plus
existing Chromium/WebKit end-to-end cases on three viewports.
No production beta, real corpus or unrestricted reading capability.
