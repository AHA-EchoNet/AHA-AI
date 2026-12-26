# Academy 9.8 — optimization diagnostic

The full-context models in 9.5–9.7 selected their initial weights.
Before scaling again, test intentional memorization of eight training
pairs and record actual train accuracy and loss separately from validation.
Run a fixed grid of three learning rates with standard cross entropy and
one margin-augmented objective, each at two seeds. The margin term penalizes
low correct-vs-wrong score separation, not factual uncertainty.
Evaluate training and validation frequently, including early checkpoints.
Select the single best configuration/checkpoint by validation loss only.
Evaluate the repeated 9.7 test set once after that selection, and remove the
passage as an inference control. The diagnostic does not provide a new
independent benchmark; repeated evaluation is exploratory. Tiny-set fitting
is intentionally in-sample and not evidence of generalization.

Also isolate the Micro curriculum's sibling academy_pilot import to fix
the six remaining import failures caused by the knowledge module of the
same name. No authentic training or deployment.
