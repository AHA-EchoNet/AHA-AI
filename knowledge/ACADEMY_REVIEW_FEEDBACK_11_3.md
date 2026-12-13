# Planning checks after a refutation

Call queue.plan_hypothesis_checks(expected_head=saved_head) after saving a
checkpoint. The method replays that history. It excludes later queue events.
Check exceptions and unresolved before using the recommendations.

Priorities are a deterministic review policy. First fill missing labels on
the original witnesses. Next compare conflicting predictions, then repeat
an alternative rule or recheck the observations. Across scopes, only retest
an active rule with the same subject, property, factors and matching values.
Never transfer a refutation or assume that labels mean the same thing.

Identical tasks merge. More distinct triggers break ties within a priority.
The findings list indexes the refutations returned by review_mistakes for
the same head. The plan is private and does not change the training set,
modify a rule, schedule an observation or approve any proposed explanation.
It can suggest a repeat on later calls until the underlying evidence changes.
