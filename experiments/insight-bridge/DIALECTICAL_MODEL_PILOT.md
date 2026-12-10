# Dialectical model pilot and intellectual quality review

This is a synthetic experiment, not a production or private-data feature. Use the pinned upstream checkout specified by insight-bridge.yml, Node 22 and an explicitly installed OpenAI SDK. No model calls are made by CI or offline review commands.

1. With a locally configured OPENAI_API_KEY and a deliberately selected model, run:
   node experiments/insight-bridge/dialectical-pilot-cli.cjs pilot /path/to/upstream MODEL 12 --allow-paid-synthetic > pilot.json
2. Generate a worksheet without author labels or model identity:
   node experiments/insight-bridge/dialectical-pilot-cli.cjs worksheet pilot.json > worksheet.json
3. A reviewer who has not seen the expected labels should choose the best proposal or none and judge whether the pair deserves further inquiry. Rate each nonempty proposal from 0 (fails) to 2 (strong) on source_fidelity, novelty, preserves_valid_prior, handles_tension and productive_question. Missing questions in author reference/weak proposals cannot receive credit for productive_question; score each dimension separately. Record reasoning. Null options have null ratings.
4. Submit a review JSON with worksheet_id, reviewer_id and cases (one object per case: id, preferred A/B/C/none, worth_inquiry boolean, ratings object with A/B/C keys, reason).
5. Run:
   node experiments/insight-bridge/dialectical-pilot-cli.cjs score pilot.json review.json

The pilot caps provider requests at the explicit budget (1..12), 1200 output tokens per request, with no SDK retries. The budget is a request count, not a currency guarantee. Report includes deferred, not-retrieved and failed cases. Never count them as correct abstentions. No automatic publication. Review score uses a conservative gate requiring full source fidelity and novelty and at least adequate scores on the other dimensions. This is a proposed rubric, not calibrated evidence of performance. Reference/weak suggestions are author-created, and their lack of questions is a comparison limitation. Review identities and independence are not authenticated. The tiny development corpus is not an independent holdout; require a larger unseen corpus, independent review and source/privacy approval before production. No secrets or pilot outputs belong in git.

## Convergence with the canonical AHA-EchoNet review pipeline

The older experiment above remains historical. The new cross-repository adapter delegates the next shared synthetic quality evaluation to AHA-EchoNet itself: no independent replacement rubric, duplicated classifier or new knowledge store. The ten executable/data inputs are pinned to commit f65c052c56f8bb84daa4b70c5ac95f75a4a8f883 and checked against exact Git blob hashes before loading. Use `node experiments/insight-bridge/canonical-quality.cjs UPSTREAM reference`, `... UPSTREAM worksheet REPORT`, or `... UPSTREAM score REPORT REVIEW`. This consumes canonical-format synthetic reports including the local CPU benchmark. The local benchmark adapter is available programmatically with explicit opt-in and a supplied client; no live provider is configured. CI uses a fake client and verifies that missing responses stay missing and quality assertions are not invented. This does not certify model ability or enable live personal-source integration. Both repositories remain draft. Update the pin only after inspecting the canonical changes and passing cross-repository tests.
