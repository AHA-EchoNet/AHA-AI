# AHA AI 3.4 — context retention

A controlled paired synthetic exercise: an early sentence assigns a red
or blue token to a named person and storage location. The question and
all distracting filler are otherwise identical within each pair. 48
groups, 96 records, 72/12/12 train/validation/test. Both colors occur
once in each group, and both records stay in one split. The training
tokenizer is fit only on frozen train records. Deterministic filler is
inserted after the early sentence using suffix length only; it must
produce identical final 128 prompt tokens for both members of every pair.
All full prompts and answers must fit 256 tokens.

Two seeds train from scratch, 500 steps each, 4 layers, width 128, context
256. Evaluate the same selected checkpoint twice, retaining the entire
prompt or clipping to the latest 128 tokens. Compare exact answers AND
complete contrast pairs. Identical clipped prompts cannot solve both
members. This is an inference ablation, not an independent comparison of
128- and 256-token architectures; clipping changes positional context.
A result above chance on this narrow task is not proof of general long
context comprehension. No held-out final test opened, no real AHA data
or model weights published. New training and tests pending.
