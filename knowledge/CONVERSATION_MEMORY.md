# AHA AI 3.6 — explicit session memory

ConversationMemory is a standalone Python component. It is not yet wired
into the chatbot. A caller must supply subject, field, value and the user
excerpt, explicitly confirm saving and explicitly request correction.
The excerpt must contain the value; this is a basic consistency check,
not proof that the speaker said it or that it is true. No model guesses
what to store. No implicit overwrites. Separate keys and sessions,
original/current retrieval, correction history, removal of all entries
for a key, session clear, 256-event cap. No file writes, external calls,
accounts, cross-session persistence or automatic user profiling.
Removal clears the component's references, not copies outside it or
physical RAM. All data are user statements, not independent facts.

Six tests use synthetic values. Future integration must expose explicit
save/correct/forget controls and not silently use these records as sources.

Context experiment repair: after fixing import order, run 48150471378
failed before training because whole filler paragraphs overshot the
256-token budget. Add filler one short sentence at a time, retaining
the identical last 128 token check and full prompt length guard.
No context experiment results yet; rerun required.
