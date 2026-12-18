# AHA Training Academy 4.9 — synthetic learning laboratory

Run from repository root with PyTorch installed and an existing private parent:

```sh
python experiments/micro-1.0/pilot_learning_lab.py --synthetic-only --out PRIVAT/lab --steps 10 --seeds 42 43 44 --interval 2
```

The lab trains small and wide-long using the same generated synthetic fixture,
tokenizer, paired seed, batch size, learning rate, step budget and validation
schedule. It records exact train and validation file digests. Architecture
and context length differ together, so this is a comparison of presets,
not an isolated causal test of model width or depth. Equal steps do not
guarantee equal training tokens or computational cost; token equality is
reported separately. Validation loss is not an independent test score.

Each run has its own private directory, checkpoint and learning curve.
The comparison summarizes initial, final and best validation NLL, token counts,
parameter counts, paired differences and descriptive across-seed mean,
range and sample standard deviation. The fixture is deliberately small;
do not infer language competence or a statistically proven winner from
three seeds. No authentic archive, evaluation questions or production
checkpoint is used. No model release is produced.

The regression suite includes a real six-step experiment for each of two
presets and three seeds, plus tests of mismatched evidence and reporting.

```sh
cd experiments/micro-1.0
python -m unittest test_pilot_learning_lab -v
```

Authentic training is still blocked until individually reviewed data,
documented rights and independent evaluation are available.
