# AHA Micro FM paired training 9.2

Baseline: run 49738352167, full rankers 25/40 and 27/40; both 3/16 contrast pairs. Source-free controls 0/16 pairs. All 996 preflight checks passed. Return advice remained 0/8 on each original held-out set.

Follow-up pins FM commit 2e91ae253c86f7dc95698dd2a364fd2967d336d0. It introduces 288 synthetic pairs (576 tasks), 192 train/48 validation/48 test pairs and fresh test phrasing. Complete pairs stay together in the same training batch. Compare cross-entropy, cross-entropy plus a margin against the highest incorrect answer, and a source-free training control, with identical architecture, seeds 42/73, 320 updates per arm. Select each checkpoint by validation pair accuracy, then validation loss; report each fixed arm on fresh test families without selecting a winner from test. Inference ablation remains a matched control. The old contrast exam is not used to train. Position invariance is structural, not evidence of semantic competence.

Six research jobs, 1,920 planned gradient updates. No real save data, deployment or replacement of AHA production model. Fresh synthetic scores are not directly comparable to 9.1's original test percentages.
