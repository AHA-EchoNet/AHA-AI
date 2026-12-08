# AHA AI Lab 0.2

A standalone experimental Norwegian character-level causal Transformer trained from random initialization on CPU. No pretrained weights, external inference service or private user data. AHA Micro 0.1 is preserved separately.

## Run

Python 3 and PyTorch are required. Install with `python -m pip install -r requirements.txt`.

- Generate after training or with a checkpoint from the original archive: `python aha_lab.py --prompt "Nora tok"`
- Retrain from scratch: `python aha_lab.py --steps 300 --batch 8` (replaces the checkpoint and report).

## Experiment

1,013,632 parameters; 5 Transformer encoder layers with a causal mask; width 128; 4 attention heads; context 96 characters. 13,068 synthetic training sentences, 1,452 disjoint same-template validation sentences, 1,000 disjoint sentences from two entirely unseen templates. 300 steps, 230,400 sampled characters, CPU only. Evaluation uses eight fixed random batches per split, not every character in each split.

Same-template validation loss fell from 4.3271 to 0.8686 nats/character. Unseen-template loss fell from 4.3787 to 2.5151, but reached a lower 2.3652 at step 150. Only the final checkpoint is included. This suggests specialization to familiar patterns; the unseen-template metric is a diagnostic, not an independent general-language benchmark. The final samples contain many errors and do not establish conversational or factual capability. Results across 0.1 and 0.2 are not directly comparable because the datasets and alphabets changed.

Causal masking, disjoint sentence splits, and exact prediction equality after checkpoint reload passed. The original experiment archive contains the measurements and unedited samples.

Next: collect legally usable diverse Norwegian text with documented provenance, use a dedicated validation split by source, save intermediate checkpoints, compare a baseline on identical evaluation data, and test a subword tokenizer. Do not use private account data for training.

This directory carries the original prototype source. Archived weights and logs are not included.
