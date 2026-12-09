# AHA Tokenizer 0.9 candidate

A deterministic byte BPE reference implementation in pure Python. All 256 UTF-8 bytes are supported, plus PAD/BOS/EOS and learned merge tokens. Default target vocabulary 1024; actual vocabulary may be smaller when no frequent pairs remain. It preserves exact text, including Norwegian letters, spaces and unfamiliar Unicode. No pretrained vocabulary or model is used.

From knowledge/:
```
python -m unittest discover -v
python freeze_corpus.py freeze examples/demo.jsonl --out /tmp/aha-demo-009 --demo
python aha_tokenizer.py fit /tmp/aha-demo-009 --out /tmp/aha-tok-009.json --vocab 512 --allow-demo
python aha_tokenizer.py evaluate /tmp/aha-demo-009 /tmp/aha-tok-009.json
```

Fitting verifies the manifest and train bytes and never opens validation, test, exam or retrieval files. Validation evaluates exact encode/decode round trips and bytes per token without updating vocabulary. Save the tokenizer hash with experiment metadata. Do not train on demo material except for smoke testing. The current algorithm counts pairs repeatedly and is intended for small pilots, not large-scale corpora; optimize before a large production run. A vocabulary learned on 12 synthetic records is not a useful Norwegian model. No production training or new language model is claimed by this commit. Generated tokenizer files may contain learned source fragments; keep them private unless publication rights are established.
