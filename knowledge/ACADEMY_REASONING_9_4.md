# Academy 9.4 — targeted synthetic understanding experiment

Train fresh Micro weights on answer-label supervision with every permutation
of each question, rather than general next-token prediction alone. Eight
training topic families and six lexical ambiguity pairs are separate from
validation and held-out topic families. All authored rows are synthetic.
Validation cross-entropy alone selects weights. Report untrained and selected
weights on both the held-out family split and the existing 28-item Academy
exam; report strict order-invariant accuracy and first-order accuracy.
The held-out split is template-related, not independent or blind. Exact
prompt disjointness is checked; no claim of semantic independence is made.
The fresh model differs from 9.3 in architecture and objective, so compare
within this experiment rather than attributing cross-version differences
solely to training. No real source training or semantic truth certification.
