# AHA AI 1.9 — local browser model experiment

The static search-only build is unchanged. A separate build trains the small Micro model from scratch on the fixed 480-row synthetic practice fixture, exports its validation-selected weights and tokenizer, then attaches a separate text-continuation panel. Search and generation are independent; no source-grounded answer is claimed. There is no external AI service. A Web Worker runs a direct JavaScript implementation of the causal Transformer on CPU, with a 16-token generation limit and timeout.

```
python experiments/micro-1.0/export_browser_micro.py --out /tmp/aha-model-demo --reference /tmp/aha-parity.json
node experiments/micro-1.0/static_demo/micro-parity.cjs /tmp/aha-model-demo /tmp/aha-parity.json
python -m http.server 8765 --bind 127.0.0.1 --directory /tmp/aha-model-demo
```

The parity test compares tokenizer IDs, final-position logits and greedy output tokens against PyTorch on four prompts including Norwegian letters and context truncation. Only synthetic weights can be built via this fixed-input command. The public workflow uploads the built synthetic site, not the training or exam directories. Browser-specific performance and Safari/iPad verification remain necessary; Node parity is not browser UI testing. No real AHA material or production model is included. GitHub Pages remains disabled; artifact creation is not deployment.
