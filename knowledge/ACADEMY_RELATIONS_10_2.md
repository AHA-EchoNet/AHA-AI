# Academy 10.2 — relation reasoning

88 invented concept labels in disjoint training/validation/test groups.
Six contrast types: stipulated synonym equivalence, symmetric antonymy,
non-transitive antonymy, hierarchical chains, hierarchy direction and
the boundary between relatedness and subtyping. 72/24/36 pairs.
The rule reference receives structured premises and returns supporting
premise indices (or not entailed). Its score is a consistency check of the
constructed task generator, not evidence of learned or real-world semantics.
The neural ranker sees only rendered text, rule instructions and candidate
answer. It is compared with its initial weights and a premise-free arm
at two seeds, with different premise wording across splits. Validate
checkpoint selection by loss only. No actual natural-language extraction
of structured facts is implemented. Real synonyms are contextual and
need not be transitive; equivalence here is explicitly stipulated.
No inference from unreviewed Academy concept graph hypotheses, no canonical
graph writes, no dictionary verification, no authentic training. 
