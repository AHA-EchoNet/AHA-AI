# Academy 9.5 — candidate content ranking

The 9.4 label-prediction experiment failed to give stable answers. Replace
label prediction with an independent scalar score per candidate, trained
with a within-question softmax objective. Position invariance is architectural,
not evidence of understanding. Both arms share initialization, tokenizer,
training schedule and validation-based selection; one arm omits the passage.
An additional inference-time ablation removes the passage from trained
full-context weights. These controls help distinguish passage use from
question/option shortcuts. Report correct answers and accuracy by domain.

The same 60 training, 16 validation, 24 held-out template-related questions
and the 28 public Academy exercises are used for continuity. The held-out
questions were already evaluated in 9.4, so they are a repeated diagnostic,
not a fresh blind benchmark. No authentic training, production deployment
or verified new insight generation. The ranker is a discriminative model,
not a replacement for the text-generating Micro checkpoint.
