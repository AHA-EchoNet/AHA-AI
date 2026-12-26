# Writing capacity 3.9 — verified development results

CI run: https://github.com/AHA-EchoNet/AHA-AI/actions/runs/51935535186

Synthetic-only, 64 training examples, shared tokenizer, 160 updates per arm. Four checkpoints reloaded successfully. Width/layers changed jointly from 64/2 to 128/4; parameter counts 165632 and 924416. Initial weights cannot be matched across architectures.

| Seed | Target tokens per arm | Base development perplexity | Large development perplexity | Base examined perplexity | Large examined perplexity |
|---|---:|---:|---:|---:|---:|
|42|27244|103.8264|113.3598|105.0879|119.8752|
|73|27605|103.6447|113.4880|103.2724|110.0251|

All 32 development generations failed the exact anchor diagnostic. Neither architecture demonstrated coherent revision. The larger configuration underperformed on both seeds at this budget; this does not establish that larger models are intrinsically worse. Reused development probes are not independent. No authentic training or production authorization. Next: compare longer fixed training budgets on synthetic data, then separately evaluate data quality and volume. Do not tune on an independent editorial exam.
