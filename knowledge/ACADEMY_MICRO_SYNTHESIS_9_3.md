# Academy 9.3 — actual synthetic Micro synthesis probe

The dedicated CI experiment trains a fresh wide-insight Micro checkpoint
on the existing synthetic Norwegian practice corpus, validates checkpoint
and tokenizer identity, and runs genuine neural inference. It compares
untrained and validation-selected trained weights on the 28 existing authored
semantic/dialectical tasks, using all option permutations and abstaining
on order sensitivity or context overflow. Exact full exam passages are
checked against training and validation text; this is not an independent
or blind benchmark, nor proof of no semantic leakage.

Three synthetic event probes send the actual model continuation into the
synthesis field of the existing 9.1 generator contract. All other fields
are explicitly rule-based. Invalid/empty output is rejected, with no fallback
masquerading as a model result. The report includes raw synthetic samples,
structural comparison, and aggregate scores. Structural acceptance is not
linguistic quality or truth. No private source text, canonical write or
authentic training is permitted. The workflow may complete successfully
even when the model scores zero: the experiment measures limitations.
