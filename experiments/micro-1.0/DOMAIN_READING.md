# AHA AI 4.8 — held-out domain source reading

4.7 fixed scaling run 48162920534 was still in progress at creation.
This is a separate training experiment, not an evaluation of those
checkpoints. It uses the existing answer-only scale-base architecture,
300 steps, two seeds 42/43. 288 original fictional exercises (144 train,
72 validation, 72 test). Whole domain labels are held out: film, language,
society, food train; history and education validation; natural science
and psychology test. These are fictional settings, not factual lessons.
Within each group, two codes are swapped; questions stay identical.
A third person is absent, with expected answer unknown. Full source and
question-only evaluations on the same 72 held-out cases report exact
match, 48 answerable cases, 24 unknown cases, 24 complete contrast pairs,
and both test-domain scores. No gold answer or retrieval supplied.
A complete pair requires both counterbalanced answers correct. The
question-only deterministic baseline cannot solve both swapped answers
for any pair. No claim of independent domain expertise, genuine unseen
task structure or model quality until runs complete. No real source
training, no private information or checkpoint publication. Four unit
tests, two experiment jobs, reports only.
