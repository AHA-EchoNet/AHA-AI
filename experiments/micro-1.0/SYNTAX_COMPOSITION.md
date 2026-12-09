# AHA AI 3.2 — syntactic recombination

The 3.1 answer-only objective scored 25/84 compared with 26/84 for the
full-text baseline on the same synthetic grammar validation set (run
48147530209). Neither answered any word-order, noun or verb items correctly.
Do not replace the baseline based on that result.

The new synthetic experiment isolates word order with familiar words in
unseen subject-verb combinations: eight subjects, six verb-object pairs,
three fronted time expressions and three subordinate-clause adverbs.
48 groups, 288 exercises, 216 train / 36 validation / 36 test.
All words appear in training but exact subject-verb pairs are disjoint.
The same two objectives are compared on the 36 validation items; the new
test split is not evaluated or used to choose settings. This easier
compositional benchmark is not directly comparable to the earlier
unseen-lexeme grammar benchmark. No external model or real AHA content.

The Alpha offline test failed specifically at WebKit file navigation while
the network was simulated offline (run 48147209166). The new test keeps
file:// navigation and blocks HTTP(S) requests using routing, checks
that none were attempted, and does not claim simulated offline mode.
The physical iPad and WebKit fix remain unverified until tests pass.
