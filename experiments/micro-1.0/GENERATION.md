# AHA Micro 1.1 candidate: text generation

Run after training Micro 1.0:
```
python experiments/micro-1.0/generate.py /tmp/aha-run/micro.pt /tmp/aha-tokenizer.json --prompt "Hva er historie?" --prompt "Det norske språket" --count 40 --out /tmp/aha-run/samples.json
```

Inference checks tokenizer hash, corpus ID, mode and vocabulary size against the checkpoint. Greedy decoding uses temperature 0. Seeded sampling uses top-k or all available tokens (top-k 0). PAD/BOS cannot be generated; EOS stops generation. Invalid UTF-8 is replaced visibly and flagged. Long contexts are truncated to the model's most recent 64 tokens.

This is raw model generation without retrieval or a pretrained model. Demo samples are deliberately not presented as meaningful answers. The first successful 1.0 smoke run (48052150435) used 126528 parameters, 349 vocabulary tokens, 7 training records, 2 validation records and 2484 processed target tokens over 25 steps. Validation loss moved from 5.9348765 to 4.8457926. These values only verify the synthetic pipeline, not Norwegian proficiency. CI emits synthetic samples and report only. Never publish real model outputs or weights without appropriate review. Next milestone: evaluation of generated language and closed-book answers on a sufficiently sized reviewed corpus.
