# Academy 10.0 — scale and generalization

Previous experiments establish fitting but not transfer. Add six skills
with four training template families, one validation family and one test
family, with distinct entity inventories. 384 training pairs, 48 validation
pairs, 48 new test pairs. Compare a 96-pair subset against all 384 pairs
with the same 400 updates and model configuration, across two seeds. A third
arm removes passage text. All arms share the tokenizer learned from full
training prompts; thus only labeled training variety is varied, not
tokenizer vocabulary. Equal updates do not imply equal input tokens.
Report within-seed results, initial model, validation-selected checkpoint,
and inference ablation; retain the prior 9.9 exam as a repeated diagnostic.
No test selection. The synthetic templates are not externally validated;
this is an exploratory controlled experiment, not proof of general language
understanding. No authentic material, neural language generation, or
production deployment. Lexical semantic learning needs a separately
reviewed source-grounded corpus; do not pretend these six skills cover it.
