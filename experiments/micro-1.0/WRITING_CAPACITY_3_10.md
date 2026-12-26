# Writing capacity 3.10 — fixed budget results

Verified CI: https://github.com/AHA-EchoNet/AHA-AI/actions/runs/51943150497

Six successful paired jobs, 12 checkpoints reloaded, 14000 updates. Synthetic 64-example training set; reused development probes, not independent.

| Steps | Seed | Tokens per arm | Base perplexity | Large perplexity |
|---:|---:|---:|---:|---:|
|500|42|85710|194.3548|447.1577|
|500|73|86486|231.6012|440.4766|
|1000|42|172043|865.9345|1033.1526|
|1000|73|172377|873.8738|1077.3724|
|2000|42|342048|1990.7955|3023.2953|
|2000|73|344675|1855.4772|2504.2740|

Zero exact anchors across 96 development generations. Both architectures deteriorated relative to 160 updates. Consistent with overfitting, not proof of the sole cause. Do not increase steps on this corpus further. Prioritize diverse corpus expansion, source rights review, separate validation for stopping, and independent editorial assessment. No model promotion or authentic training authorization.
