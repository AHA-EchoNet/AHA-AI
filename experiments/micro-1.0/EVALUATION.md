# AHA Micro 1.2 evaluation candidate

The 1.1 smoke run 48052968690 generated the continuation " snb) =ork (dknven)." after "Hva er historie?" and "." after "Det norske språket". Both decoded as UTF-8 but neither demonstrated useful Norwegian proficiency. The next evaluation distinguishes functioning code from actual language competence.

Run after the synthetic smoke training:
```
python experiments/micro-1.0/evaluate.py /tmp/aha-corpus /tmp/aha-run/micro.pt /tmp/aha-tokenizer.json --out /tmp/aha-run/exam-report.json --allow-demo
```

The evaluator checks the exam against the exact frozen corpus ID and checksum. It passes only the question and answer prefix to the model (no retrieval, options or gold answer). Greedy generation is scored by strict normalized exact match, not substring matching. The report also measures empty output, UTF-8 validity and repeated word trigrams. These metrics do not establish grammar or semantic quality. Alternative valid answers may fail exact match; human review and larger independent benchmarks are necessary. This tiny synthetic exam cannot establish general knowledge. Keep real exam reports private and do not tune on final test results; use validation for development. No new production training is claimed.

## Longer demo run: more steps were not better

On the same frozen synthetic fixture, tokenizer, batch size 4 and seed 42, the observed validation loss was 4.846 at step 25, 4.507 at step 75 (the lowest of the checkpoints measured every 25 steps), and 5.794 at step 300. Both the selected and final checkpoints scored 0/2 on the held-out closed-book quiz. This run used only seven training records and 58 validation targets. It demonstrates why to retain the best observed checkpoint, not an optimal training duration or a measure of Norwegian proficiency.

Reproduce by running the README's demo training command with `--steps 300` and a fresh output directory. Use `micro-best.pt` for the validation-selected weights and `micro.pt` for the last step. The exam runs only after training; its answers do not select the checkpoint.

## Match the question tokens at training and generation

The default training protocol is now `prompt-boundary-v1`: quiz records are
encoded in two pieces, ending the first at `Svar:`. This keeps the same raw
text and tokenizer while preventing byte-pair merges across the question/answer
boundary. Non-quiz text is unchanged. Older checkpoints remain readable and
are reported as `whole-text-v1`. Use `--quiz-tokenization whole-text-v1`
when reproducing the older training protocol.

With the saved 512-token tokenizer for the 480-record fixture, the previous
protocol encoded a different question prefix on 122/128 training quizzes and
28/32 validation quizzes. The new protocol matched all 160 train and validation
prefixes. In a comparison at fixed step 175 (seed 42, batch size 8, same corpus
and tokenizer), both checkpoints still answered 0/32 validation questions
exactly. There were 3 empty outputs before the change and none after it; more
text was not more correct. The token sequences differ, so the protocols'
per-token validation losses are not directly comparable. The held-out exam
was not run for this comparison.

Use `evaluate.py ... --split validation` for iteration on a frozen corpus
with validation quizzes. The default `--split test` is for a final exam.
