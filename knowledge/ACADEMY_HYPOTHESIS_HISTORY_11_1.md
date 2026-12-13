# Local hypothesis checkpoints

Use the existing private ReviewQueue and 10.9 observation annotations.

    first = queue.checkpoint(labels, expected_head=None)
    # After processing more events, supply only newly available labels.
    second = queue.checkpoint(more_labels, expected_head=first["head"])
    history = queue.hypothesis_history()
    count = queue.verify_hypotheses(expected_head=second["head"])

Keep the latest head separately for rollback detection. The digest chain
detects accidental edits, not authorship. Verification reconstructs the
selected checkpoints from the queue, original journals and saved labels.
Keep old sources and the original review context. Labels may be added but
not silently changed. A corrected baseline needs a separate history.

Each call records one assessment, not every intermediate queue state.
Use through=n for successive processed prefixes. Incomplete prefixes and
stale writes are rejected. Repeating an identical assessment is idempotent.
Read report.exceptions and missing fields before interpreting results.

States track the factor set for each entry and claim across checkpoints.
Consistent means no counterexample in retained observations. An opposite
outcome with compatible but incomplete labels is a possible counterexample,
not a statistical confidence change. Complete matching labels with opposite
outcomes refute a deterministic rule. The reason contains both source spans.
Missing data alone does not reverse an earlier refutation. A simpler rule
can supersede a consistent combination. Cross-scope suggestions are retained
in each report but do not change a local rule automatically.

Storage is unencrypted in the queue database. Snapshots include observations
and context labels. Use a private directory. No autonomous checkpointing,
canonical memory writes, model updates or truth verification are performed.
