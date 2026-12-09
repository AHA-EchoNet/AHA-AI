# AHA AI 4.9.1 — evidence reading and abstention

4.9: seven CI runs passed, including 48164088764. The earlier 4.8 source
reading experiment failed abstention (0/24 per seed) and only completed
1/24 and 4/24 contrast pairs. Do not tune and retest that examined exam.

Fresh synthetic evidence-v2 corpus: 1152 tasks, 768 train, 192 validation,
192 test. Four training domains, two validation and two test domains.
Six source wordings; four train, two completely new test wordings.
Labels rav/jade, two attribute types kode/merke, six new name triples.
Each contrast pair swaps the code assignments, leaving the question fixed.
Half of the tasks are unanswerable: missing person or missing attribute.
The attribute name alone cannot identify whether a query is answerable.
No real psychology or natural-science claims are made.

Two fixed random seeds, scale-base 256 context, 800 answer-only steps,
same train-only tokenizer and validation loss checkpoint selection.
Evaluate full source on 192 fresh test cases, 48 contrast pairs, 48
missing-person and 48 missing-attribute tasks; no-source condition has
192 unanswerable questions and separately records original-gold accuracy
as a counterfactual diagnostic. No-source accuracy against original gold
is not a quality target. Report provisional engineering targets: >=80%
complete contrast pairs, >=90% each missing type and no-source abstention.
Always answering unknown cannot meet the contrast target. All results
must be interpreted separately by seed; the different test distribution
prevents direct improvement claims against 4.8. No production promotion,
private data, published weights or independent real-world exam.
Five tests, two training jobs; results pending.

Limitation: no-source cases are evaluation-only in this protocol, so
generalization to no-source prompts remains a separate empirical question.
Next 4.9.2: integrate a read-only synthetic insight preview into local
chat without granting persistence or model synthesis authority.
