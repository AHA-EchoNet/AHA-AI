# AHA AI 3.5 — conversation updates

Syntax v2 verified on run 48148475646: seed 42 full-text 59/72,
answer-only 66/72; seed 43 full-text 52/72, answer-only 72/72.
Means 77.1% and 95.8%. These are the same validation items across
seeds, not independent test samples. Final test remains unused.

Context 3.4 run 48148829585 failed at test import, before training.
Import context_memory first so train registers the knowledge module path.
No context-retention score exists yet. The new tests must confirm the fix.

Dialogue v1: 192 synthetic questions in 48 groups, 144/24/24 splits.
Each group has opposite color assignments and questions for before/after
a correction. A different speaker repeats the original color as a
distractor. This prevents a fixed first/last-color rule from solving
every item. Full-text and answer-only training, two seeds, 300 steps,
wide-long preset. Report both exact-match accuracy and complete groups.
The entire dialogue is provided in the current prompt; no persistent
conversation memory, actual user conversations or production AHA data.
No change to default deployed model. All new experiments pending.
