# AHA Micro 1.4 candidate — capacity comparison

The previous expanded experiment (48097023864) reported 136960 parameters, 31167 processed tokens, validation loss 6.257 to 4.522 and 0/32 test answers. Later development added best-checkpoint selection, prompt-boundary encoding and role contrast tests. This change preserves those features.

Compare small (2 layers, width 64, context 64), wide (4 layers, width 128, context 64), and wide-long (4 layers, width 128, context 128). Each uses 4 attention heads, same frozen synthetic corpus, same tokenizer, seed 42, 150 steps and batch 8. The comparison uses the validation-selected checkpoint and validation quizzes only. No new final exam is run by the comparison. Equal steps are not equal FLOPs; context changes window sampling and processed tokens, which are reported. The fixed-context small vs wide comparison isolates capacity better than small vs wide-long. No claim of language proficiency or production training. Run after preparing the practice corpus as in knowledge/NORWEGIAN_PRACTICE.md.

```
python experiments/micro-1.0/compare_presets.py /tmp/aha-practice-corpus /tmp/aha-practice-tokenizer.json --out /tmp/aha-capacity
```
