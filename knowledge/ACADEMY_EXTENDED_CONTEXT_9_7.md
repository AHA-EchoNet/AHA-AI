# Academy 9.7 — expanded contrastive understanding

Retain 9.6 pairs and add temporal ordering, deduction, grammatical gender
and causal isolation in explicitly constructed examples. Use 54 train,
14 validation and 28 test pairs. Repeated 9.6 test items are not new
holdouts; the new families are template-related, not independent.
Use a bidirectional encoder with masked mean pooling and last-token
representation. Each update contains both sides of four contrast pairs.
A matched passage-free control and inference ablation remain mandatory.
Select weights by validation loss, including the initial checkpoint.
The model is a discriminative research encoder, not a generative model.
All material is synthetic; no authentic learning or deployment.
Rename the colliding Micro test module and explicitly load its sibling
academy_pilot rather than the knowledge module with the same name.
