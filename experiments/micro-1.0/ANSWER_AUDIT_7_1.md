# Academy 7.1 — answer audit

The assistant checks response evidence against the same checksum-verified,
topic-scoped index used for retrieval. Source identity, title, kind,
citation revision and exact excerpt must match. Retrieval returns complete
source excerpts, whereas the narrow action grammar returns a verbatim
supporting clause. For an extracted answer the same deterministic grammar
is replayed on that record. The original selector checks ambiguity over
all scoped records; the audit is not an independent language parser.
Unknown, duplicate or changed evidence and unsupported answers are rejected.

Uncertain searches return no answer. Experimental model text remains
separate from source extraction and is never promoted to a verified answer.
An audit failure returns only a generic HTTP error, with no partial result.
The user can inspect a short answer-origin explanation in the conversation.
The audit does not establish that a source is accurate, current, complete
or independently reviewed. Demo data remains explicitly labeled.
Memory and reflection are separate paths, not covered by this source audit.

Tests exercise mutated evidence, false answers, extraction replay, HTTP
failure isolation, and visible answer-origin labels in Chromium/WebKit.
All existing privacy and local-only constraints remain. This does not
authorize authentic training, deployment, or access from another device.
