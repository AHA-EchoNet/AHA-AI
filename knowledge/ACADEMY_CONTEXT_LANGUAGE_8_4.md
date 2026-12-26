# Academy 8.4 — contextual language study

A separate private contextual worksheet extends the 8.3 spelling exercise.
29 authored target forms route occurrences to review questions about reference,
relation, grammar, modality, discourse, ambiguity and historical concepts.
These are hypotheses/questions, not verified dictionary glosses or source claims.

For instance, the constructed sentences “Han kunde komme” and “En kunde kom”
show why the same spelling cannot determine the grammatical function or meaning.
The question is identical, but the surrounding words support different readings.

Run against the pinned archives and mixed inventory:

```sh
python knowledge/academy_literary_worksheet.py ARKIV --private-context-study PRIVAT/historisk-kontekst.json
```

Source identity and original Unicode offsets are retained. The public standalone
probe prints aggregate counts only; it is not the mixed pilot inventory.
Review fields for grammar, meaning, alternatives, evidence spans, historical
context, dictionary evidence and uncertainty are intentionally blank.
No reviewed glosses, permissions, training approval or training are created.
The summary accepts only untouched pending annotations and rejects changed spans
or injected glosses. A future reviewed-gloss format needs separate evidence,
edition and rights verification. No change to the modern Bokmål pilot.
