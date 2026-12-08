# AHA AI 3.7 — local chat memory

The loopback-only Python chat server now exposes POST /api/memory using the
existing origin/host checks, JSON size limit and explicit X-AHA-Request header.
A new UI panel starts a separate random-token session per tab, saves and
corrects explicitly confirmed statements, shows current/original/history,
forgets all entries for one key and closes the session. New conversation
closes the session before clearing the conversation. The token lives in JS
memory, not browser storage. No memory text is added to retrieval or model
prompts. All stored values are user statements, not verified facts.

Maximum 16 simultaneous sessions, 256 events per session. On each memory
request, sessions idle for 30 minutes are expired. Reloading/closing a tab
does not immediately remove the server copy; use the explicit close button
before leaving. Idle cleanup is lazy, not a background timer; stopping
the server discards in-process state. Local deletion is not secure erasure
of physical RAM or data copied elsewhere. No authentication beyond local
session token, no remote deployment, no account or cross-device storage.
Do not expose the loopback service on the network.

Three new HTTP/unit tests verify session isolation, confirmation, correction,
deletion, closure, host/origin checks and lazy idle expiration. The static
demo is unchanged. Physical iPad and actual local browser UI tests remain
outstanding. Dialogue experiment 48150471485: both objectives 12/24 with seed
42, 24/24 with seed 43; complete groups 0/6 and 6/6. This does not establish
reliable natural-language memory. Context experiment pending.
