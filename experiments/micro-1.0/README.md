# AHA Micro 1.0 candidate

An independently initialized causal Transformer trained with AHA byte BPE tokens. Two layers, four heads, width 64 and context 64 tokens. Embedding and output weights are tied. Uses PyTorch as a numerical library, not a pretrained model. This small configuration is deliberately a pipeline baseline, not a conversational assistant.

From repository root with Python 3.11 and CPU PyTorch 2.6.0:
```
python -m unittest discover -s experiments/micro-1.0 -v
python knowledge/freeze_corpus.py freeze knowledge/examples/demo.jsonl --out /tmp/aha-corpus --demo
python knowledge/aha_tokenizer.py fit /tmp/aha-corpus --out /tmp/aha-tokenizer.json --vocab 512 --allow-demo
python experiments/micro-1.0/train.py /tmp/aha-corpus /tmp/aha-tokenizer.json --out /tmp/aha-run --steps 25 --batch 4 --allow-demo
```

Only train and validation files are opened. Training samples windows only from training records; each record has BOS/EOS and never crosses another document. PAD targets are excluded. Validation loss is measured across every validation target without gradient updates. The final checkpoint is still `micro.pt`. The lowest observed validation loss among trained checkpoints is saved separately as `micro-best.pt` (earliest step wins a tie). Checks run every 25 steps by default, or at `--validation-interval`, and always at the final step. Model selection never uses test questions or retrieved data.

Training reports actual processed tokens, model parameter count, validation history, best and final checkpoint checksums, causal attention and reload checks. A loss reduction is not guaranteed or a claim of language ability. The public CI uses only synthetic data and publishes diagnostic reports, not weights. Real training requires approved frozen data and a matching tokenizer, without demo flags. No production corpus has yet been assembled. Do not publish trained weights or tokenizers without rights review. See [evaluation](EVALUATION.md) and [generation](GENERATION.md) for the separate inference tools.
