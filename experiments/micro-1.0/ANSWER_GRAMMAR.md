# AHA AI 3.1 — answer-targeted grammar experiment

Prior full-text objective scored 26/84 on the synthetic grammar validation
set. The comparison uses the same frozen grammar corpus, train-only tokenizer,
wide-long model, random seed 42, 300 steps, batch 8 and greedy evaluation.
Unlike the baseline, the new objective masks all prompt targets, drops
explanations and supervises the answer (including a leading space) and EOS.
The question remains in causal context. Overlong questions are rejected
rather than silently truncating. Best checkpoint selected by answer-token
validation loss. Compare exact-match counts, not full-text versus answer-only
loss, since these are different objectives. Training and inference both use
the same prompt boundary. No external model or real AHA source data.

This is a controlled comparison of training objectives and output format,
not proof of improvement before CI results. Validation is not a held-out
final examination. Only synthetic reports uploaded; checkpoints stay on CI
runner. No change to existing default trainer or browser model. Three
new unit tests cover masks, context restrictions, corpus-bound comparison.
