# AHA 1.6 — source-first query interface

```
python experiments/micro-1.0/aha_assistant.py /tmp/aha-corpus "$(cat /tmp/aha-corpus/manifest.sha256)" "Hva er fotosyntese?" --allow-demo
```

The interface checks the pinned manifest and retrieval-index checksums, opens only the training-derived non-quiz search index, ranks lexical matches with a content-word threshold and returns exact excerpts with source URLs, revisions and available origin metadata. Source matches are not automatically answers. It abstains if no match passes; no model is required for lookup. A user can explicitly enable an experimental Micro draft with --experimental-draft --checkpoint FILE --tokenizer FILE. The model must belong to the same corpus; the source and question must fit with room for 16 generated tokens. Drafts are separate, marked unverified, never substituted for the answer, and are not generated when no source is found. The interface is a CLI prototype, not a public chat service. It is not general semantic search or entailment checking; keyword matches may be irrelevant, incomplete or contradictory. Real sources require approved exports; the demo uses synthetic data only. Preserve the existing role-reader and source-evidence tools independently.

Grammar run 48108315771: 26/84 validation answers, all 26 from adjective agreement (26/32); the other skills scored zero. This controlled fixture is not general Norwegian proficiency.
