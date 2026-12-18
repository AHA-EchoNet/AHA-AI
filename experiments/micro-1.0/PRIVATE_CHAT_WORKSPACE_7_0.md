# Academy 7.0 — private local AHA Chat workspace

The existing loopback-only integrated alpha now opens in Conversation.
Four workspace selectors share one in-memory session and one conversation:
Conversation, Memory, Reading lab and Insights. Reading and Insights remain
hidden unless the existing synthetic demo features are explicitly enabled.
Navigation itself performs no API request. The selected panel is exposed
with aria-pressed and nonselected panels are hidden. No new backend,
account system, persistence or external AI connection is introduced.

Memory answers and reviewed synthetic reflection exercises return to
Conversation. Switching workspaces retains the current DOM and memory
session. New conversation clears all existing conversation, memory,
reading and reflection state and returns to Conversation; if memory
closure fails, clearing stops rather than silently losing the session.

The workspace has a responsive dark design, visible keyboard focus, touch
targets of at least 44 px for navigation, and a shared reset action.
The browser test exercises the existing full local user journey plus
workspace selection, contextual followups and reset at 390x844,
820x1180 and 1180x820 on Chromium and WebKit. Screenshots and reports
contain synthetic examples only.

This is a local alpha, not an authenticated private beta. The service
still binds to 127.0.0.1, cannot be accessed directly from another iPad,
and has no authenticated account or encrypted durable conversation store.
Do not expose it on a network. Actual rights review, authentic training,
independent model evaluation, physical iPad verification and deployment
remain open. No training or production claim follows from browser tests.
