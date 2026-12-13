# Academy 8.6 — concept network

The authored seed graph contains 27 sense-level concepts, 28 relationships and
curricular domain tags. Every edge is an authored hypothesis with a review
question. The graph is not an authoritative ontology or a verified historical
dictionary. Broader links are directional and acyclic; related/contrast links
are navigable in both directions. Bounded paths retain all original edges and
never imply a new direct relationship, causality, or logical entailment.

Sixteen earlier authored exercises link to concept senses or an explicit
unresolved outcome. Authentic literary occurrences link only to candidate
senses, preserving original Unicode offsets, archive/member/passage identity,
group and split. No automatic sense selection or historical interpretation.

Private inspection:
```sh
python knowledge/academy_literary_worksheet.py ARKIV --private-concept-review PRIVAT/begreper.json
```

Public CI publishes aggregate counts only. The graph and exercise links can be
queried independently with build(), candidates(), explore(), exercise_links().
These are backend functions, not yet wired to the chat UI or a model trainer.
The next stage requires source-grounded review of specific edges, provenance,
counterevidence and scope before any claim can be accepted.
