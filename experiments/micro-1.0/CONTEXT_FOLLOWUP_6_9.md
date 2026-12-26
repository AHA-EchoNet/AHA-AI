# Academy 6.9 — bounded contextual memory follow-ups

The existing local conversation memory now issues an opaque, rotating
context anchor with each successful explicit memory answer. The anchor
identifies the latest selected subject/field within that one memory session.
It does not identify arbitrary prior chat messages.

After an answer, the chat offers "Hva er det nå?" and "Hva var det
opprinnelig?". Selecting one sends only an explicit memory_followup
request containing session, anchor and question. The server resolves the
same subject and field, selects current/original and returns its recorded
excerpt and supersession status. Neither retrieval nor the model runs.
Other phrasings outside the small supported set ask for clarification;
there is no automatic pronoun resolution or fallback to a language model.

A successful follow-up rotates the anchor. Successful memory writes,
corrections, deletion, unsuccessful explicit answers, closing and idle
expiration invalidate it. The UI removes old follow-up buttons when
another answer or ordinary question is requested. A new tab is isolated.
The feature uses the existing memory store, not a second durable memory.

HTTP tests cover isolation, stale anchors, correction, deletion,
unsupported questions, mixed-request rejection and idle expiry.
The existing browser smoke tests exercise both follow-ups across three
viewports on Chromium and WebKit. All tests use fictional data.
The browser keeps no persistent storage. This is bounded rule-based
context handling, not evidence of general learned conversation ability,
a private account service or an iPad deployment.
