# AHA AI 4.6 — independent structural reasoning audit

The audit independently replays a supplied 4.5 trace bottom-up, using
the existing 4.4 worksheet and pinned upstream engine for source binding.
It does not call the 4.5 reason() function. An iterative cycle check,
exact ancestor coverage, dependency order, original evidence objects
and signed literals must agree with the given input. Report authority
fields and conditional warning are checked exactly. Altered evidence,
rules, missing dependencies, overclaims and unrelated nodes reject.

Seven new tests exercise valid and blocked reports and adversarial
mutations. CI adds a synthetic audit report, fails the workflow if it
rejects the expected valid fixture. No automatic truth determination,
independent factual verification, learned self-evaluation or new model
training. Both reasoner and audit share worksheet validation and data;
this is independent structural replay, not an independent source review.
Only synthetic inputs; no private data, writes, or external inference.
4.5 bridge tests passed in 48162157838 and 48162143542.
Next: controlled language-model scaling experiment, with fixed splits
and actual measured validation/test metrics rather than assumed quality.
