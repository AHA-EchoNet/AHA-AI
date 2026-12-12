# AHA Training Academy 4.8 — synthetic resumable trainer

This local CPU runner accepts **only generated synthetic fixtures**. It does not
accept archive paths, reviewed writing packages, or authentic data.

Run from the repository root with PyTorch installed:

```sh
python experiments/micro-1.0/private_pilot_run.py --synthetic-only --out PRIVAT/run-a --steps 10 --stop-after 3 --interval 2
python experiments/micro-1.0/private_pilot_run.py --synthetic-only --out PRIVAT/run-b --steps 10 --interval 2 --resume PRIVAT/run-a/checkpoint-0003.pt --resume-sha EXPECTED_SHA256
```

Replace EXPECTED_SHA256 with the previously recorded digest for the trusted
checkpoint. Do not load checkpoints supplied by untrusted parties. The digest
is an integrity pin, not a digital signature. Each run writes to a new private
directory outside Git. Keep the plan, tokenizer, report, checkpoints and their
digests private; checkpoint files are not model releases.

Checkpoint contents: model and best-validation weights, AdamW state, Python and
Torch RNG states, token counter, training and validation history, step and
configuration binding. Resume requires the same plan, tokenizer, CPU runtime
version and planned total steps. Intermediate checkpoints are saved at validation
intervals and when a segment ends. A manual pause does not create an extra
validation measurement or change model selection. The best weights may be
the untrained baseline if validation does not improve.

The regression test compares uninterrupted and interrupted/resumed four-step
runs, including every final and best model tensor and recorded loss. Exact
continuation is tested only within the same CPU environment; no guarantee
across PyTorch versions or machines. An interrupted file write can leave an
incomplete checkpoint; use the last intact pinned checkpoint in a new directory.
No automatic retry, accelerator support, or disk-quota enforcement is provided.

```sh
cd experiments/micro-1.0
python -m unittest test_private_pilot_run -v
```

Production and authentic training remain blocked. The separate writing-package
preflight, actual human rights/quality reviews, and independent evaluation must
be connected and completed before adding an authentic runner.
