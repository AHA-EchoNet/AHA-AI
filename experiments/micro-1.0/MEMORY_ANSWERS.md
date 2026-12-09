# AHA AI 3.8 — explicit memory answers

The local chat accepts a separate POST /api/ask payload:
{"memory_query":{"session":"TOKEN","subject":"koppen","field":"farge","when":"current"}}
The only supported selectors are current and original. The route rejects
mixed knowledge/model requests, does not invoke retrieval or the language
model, and returns no external evidence. Missing records and expired
sessions abstain rather than falling back. Source excerpts are explicitly
confirmed user statements, not independently checked facts.

Buttons in the memory panel add a labeled answer to the conversation.
Correction, deletion and session reset remove previously displayed
memory-answer turns to prevent stale values and reduce residual copies.
This deliberately purges all memory answer turns on correction/deletion,
not just one key. Regular chat text is unaffected. The component does not
recognize unrestricted natural-language memory questions, use memory
automatically, or persist across reloads. Local server only, not static demo.

Two new HTTP tests cover exact current/original responses, session
isolation, missing/deleted records, origin checks, malformed selectors,
mixed request rejection, and separation from ordinary knowledge queries.
Browser UI acceptance is still outstanding.

Context experiment run 48150771049: two seeds, 890880 parameters, both
12/12 full context versus 6/12 clipped, complete pairs 6/6 versus 0/6.
Synthetic validation only; not general language comprehension.
