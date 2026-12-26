# Academy 9.1 — synthesis proposal pilot

The deterministic baseline combines up to eight existing proposal statements,
new text anchors and graph review questions into a clearly unverified draft.
It does not infer contradictions or discover independently validated insights.

An opt-in caller-supplied generator can produce a richer structured draft
using the same context. It has no tool or write access through this interface.
The caller must ensure privacy, trusted local execution and model identity.
No actual neural checkpoint is connected or invoked by this module or its tests.

```python
from academy_synthesis import propose
draft = propose(state, event_id, worksheet)
# Optional trusted local callable returning the specified draft dictionary:
draft = propose(state, event_id, worksheet, generator=my_generator, allow_model=True)
```

The structural gate checks exact incoming spans, complete prior IDs, bounded
fields and separation of preserved and changed understanding. It cannot verify
semantic novelty, truth, contradictions or whether the generator actually
used every prior. All six quality dimensions remain for human review.
Unmapped input abstains. No automated write to the integrated history;
existing 9.0 review requirements still apply. Tests use constructed fixtures.
