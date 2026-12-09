# AHA AI Lab 0.1

Experimental Norwegian character-level causal Transformer trained from random initialization on CPU. No pretrained model, external inference API or private user data. This is a narrow language-pattern experiment, not a chat assistant.

## Run
Use Python 3.10+ with PyTorch 2.5+ installed (see requirements.txt). Run locally from this directory:

    python aha_lab.py --prompt "Nora tok" --count 80
    python aha_lab.py --steps 400 --batch 16

The second command retrains from scratch and replaces the checkpoint and report. The prompt must use the 35-character vocabulary. Generation is stochastic with a fixed default seed. The supplied checkpoint is a PyTorch state dictionary loaded with weights_only=True.

## Experiment
- 106,432 trainable parameters; context length 64 characters; two Transformer layers.
- Original synthetic corpus: 7,680 unique text rows built from two templates; deterministic 90/10 row-level split.
- 400 optimization steps; 409,600 character targets including repeats.
- Validation loss 3.5901 -> 0.2743 nats per character; eight fixed sampled validation batches per measurement.
- Tested exact row separation, causal attention, checkpoint reload equality and separate command-line generation.
- Template overlap is substantial. The results do not demonstrate broad Norwegian language knowledge, factual reasoning or chatbot ability. No independent test set was used.

This directory carries the original prototype source. Archived weights and logs are not included. To try generation without the original archive, train a checkpoint first.

## Original archive files
- aha_lab.py: source, corpus generator, training and inference
- aha-micro.pt: self-trained weights and vocabulary
- report.json: metrics and unedited generated samples
- train.log: training console output
- requirements.txt: Python dependency

Next: broaden the legal training corpus, adopt a byte/subword tokenizer, use source-separated evaluation, and compare model sizes before scaling up.
