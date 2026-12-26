# Comparing explanations for conflicting observations

Use queue.explain(through=n) on a local ReviewQueue. Omit through for the
latest snapshot. Check waiting_at and exceptions first. Only observations
retained by the cumulative journal are compared. Repeated origin/polarity
reports skipped by detection cannot serve as additional context samples.

Use each observation's ref from the first call to attach optional declared
context in a second call, for example

    result = queue.explain([{**ref, "period": "morning", "method": "interview"}])

The period and method labels belong to a statement at a character offset,
not an entire document. Supply comparable labels using the same taxonomy.
Labels are compared exactly. They are not authenticated, inferred from
receipt order, or persisted by the queue. Save annotations privately with
the timeline cutoff for reproducibility.

Each hypothesis tests whether one label alone separates the observed
polarities. A group containing both polarities is a counterexample to that
strict separation, even when other groups fit. Missing labels preclude a
complete positive pattern. The matched_pair field gives one opposite pair
with equal labels on the two other factors, where available. Unobserved
confounders may remain. A pattern can be trivial with few samples or a
unique label per row. No probability, causal effect or winner is inferred.

The output references the timeline and original observation spans, records
the compared labels and includes a digest. Replay with identical inputs to
compare digests. This is a local review aid, with no canonical writes.
