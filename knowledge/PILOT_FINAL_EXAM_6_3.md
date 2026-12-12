# Academy 6.3 — final independent pilot exam

The final exam is a separate local command, not part of optimization or
validation selection. It replays the original archive, review, permission,
holdout and tokenizer evidence through the authentic gate. The training
entry point still returns no test texts.

After a fully authorized authentic run is complete, retain its final
checkpoint digest from trusted local run records. Use a new private report
path outside Git:

```sh
python experiments/micro-1.0/authentic_pilot_exam.py ARKIV PRIVAT/pakke PRIVAT/rettigheter.json PRIVAT/vurdert.json PRIVAT/holdout.json PRIVAT/holdout-review.json PRIVAT/run-1 PRIVAT/exam.json --checkpoint-sha EXPECTED_SHA256 --confirm-final-exam
```

The evaluator requires the completed final checkpoint, validates its
digest, plan, tokenizer, handoff and exact recorded validation schedule,
and restores the weights selected by minimum validation loss. The
untrained baseline is reconstructed from the same seed, architecture,
tokenizer and CPU runtime. Both baseline and candidate must reproduce
their recorded validation losses before examination. Only individually
accepted exam rows are scored. The report includes token-weighted
negative log likelihood before/after and the difference overall and by
source. A negative difference is improvement on this specific task;
an unchanged or worse result is also reported.

This is a predictive text metric, not an exam of semantic understanding,
reasoning, factual accuracy or general Norwegian proficiency. It is not
an independent audit of actual consent, reviewer identity or execution.
Checkpoint integrity pins are not signatures. The evaluator does not
train, optimize, select based on exam scores, or publish models. Do not
reuse final examination results to tune the model; use a new unseen
evaluation set if further changes are made. This is an operator protocol,
not a technical prohibition on repeated local invocation.

No source passages or per-passage identities are included in the exam
report. Keep even the aggregate report and its evidence digests private.
CI tests only synthetic fixtures. No authentic training or final exam
has taken place in the development branch.
