# Reviewing failed hypotheses

Call queue.review_mistakes(expected_head=saved_head) with a separately
retained checkpoint head. The queue reconstructs all checkpoints before
reviewing the same snapshot. This can be expensive for long histories.
The report is private and includes observation references and labels.

A finding records the first transition to refuted for a retained rule.
If the saved rule already predicted an outcome for the matching context,
the opposite witness counts as a failed prediction. This is retrospective
rule evaluation, not proof that a prediction was issued before collection.
Two opposite observations in a previously unseen context can contradict
the general rule without contradicting a specific prediction.

The trigger is the contrary witness or, for unseen contexts, the second
witness in journal order. The report counts distinct source ID and offset
pairs. A pattern is marked recurring only across at least two checkpoints
and two distinct triggers. This conservative convention depends on checkpoint
spacing. It does not establish independence, causality or an error rate.
Earlier findings retain the labels known at the time of refutation.
Pending uncertainties are reported separately from confirmed transitions.

Recommendations group related findings by factor set. Inspect the linked
claims before applying suggestions across scopes. No canonical writes,
automatic training, or changes to future rule selection occur.
