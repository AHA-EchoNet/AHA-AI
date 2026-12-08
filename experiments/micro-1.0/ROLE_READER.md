# AHA role reader: annotated Bokmål scenes

This prototype trains a 61,441-parameter reader from random weights. It is
separate from the AHA Micro text generator. Give it two marked people, two
marked objects, and a question. It selects a span already in the source and
returns the original spelling, including names that never appeared in
training. It does not discover the spans, answer outside the source, or
write free-form Norwegian.

```sh
python experiments/micro-1.0/role_reader.py train --out /tmp/aha-role-reader
python experiments/micro-1.0/role_reader.py ask /tmp/aha-role-reader \
  --scene '[p:Runa] hentet [o:kompasset]. [p:Tiril] hentet ikke [o:kartet].' \
  --question 'Hvem hentet?' --role person
python experiments/micro-1.0/role_reader.py evaluate /tmp/aha-role-reader --split validation
```

The original synthetic training set has 3,072 rows. Some scenes keep the text
fixed and vary the question; other pairs keep the question and candidate
order fixed and swap the action or negation. Spelling is masked for candidate
spans during encoding rather than learned as an answer shortcut. A training-only
byte tokenizer separates words from adjacent punctuation so an action word
has the same encoding in the scene and question.

One 600-step run (seed 42, batches of 32) scored 88/128 on validation, with
29/64 complete pairs. After the configuration was locked, it scored 90/128
on the synthetic test (27/64 complete pairs), against 64/128 and 0/64 from
guessing the first span. All test names, objects and sentence templates were
held apart from training, but the action vocabulary was shared. Most of the
gain came from negation: 54/64, versus 36/64 on the different-action questions.
A second initialization (seed 43, same configuration) scored 56/128 on
validation with 6/64 complete pairs; it was not run on the test split. The
stronger result is therefore not reliable across runs. Neither result
supersedes the free-text generator's score.

Use `evaluate --split test` only after freezing experiment choices, and use
new independent examples for further final measurements. No external corpus,
project content, pretrained model weights or service is used. Local weights
are not part of this draft. Before connecting the reader to AHA sources,
check the corpus rights and test candidate extraction on actual source
passages; this experiment assumes those spans are given.

## Source-only answers

For the supported two-sentence format, the separate
[source evidence path](ROLE_EVIDENCE.md) can return the exact supporting
sentence or decline to answer. It does not use this model's weights or treat
a forced model choice as evidence.
