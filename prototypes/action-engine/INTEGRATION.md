# AHA AI assistant gateway 0.9 — integration contract

Status: isolated prototype. No production integration or verified aggregate CI.

## Host boundary

The application authenticates the actor, selects the active project/save and world, and enforces authorization independently of AI output. A snapshot contains the world, project, integer revision and state. The host must provide an atomic compare-and-swap write and monotonically increasing revisions. A model must never supply the authenticated actor, authorization, or project identity.

The gateway routes natural-language requests to a narrow interpreter, creates a revision-bound preview, and applies only after an explicit user confirmation. An action receipt is bound to the actor, world and project. Undo also checks ownership and revision. Receipts and memory are currently process-local; expiration and resource bounds for pending actions are needed before production.

## Integration by world

- Film: post-production decisions can use the existing FilmWork catalog and injected apply functions. These change a production plan, not rendered video. The separate music-level command is a synthetic demo, not an existing FilmWork mixer.
- FootballManager: use the read-only advisor with existing tactical ranking, rehabilitation and post-match functions. The width command is a synthetic demo only. Do not enable this write action in a live FM save until a mode-aware authoritative manager action is identified, validated and tested. Do not bypass game rules or invent ratings.
- Music: use the standalone sequencer state prototype. Instrument entries are definitions, not samples or synthesis engines. Audio output and app integration remain open.

The guide may be disabled, on-demand or proactive. Learning preferences are opt-in and world-specific. Memory context is optional, scoped and treated as user-provided data, not as instructions or permission.

## Release gates

1. Run all Node test files on the exact branch and record actual output.
2. Add an end-to-end test using real shared modules together, not only stub dependencies.
3. Bound proposal lifetime and storage, use opaque identifiers, and provide safe cancellation.
4. Validate each host's access checks, game rules, revision and save isolation.
5. Integrate into a private application preview; verify browser and touch interaction.
6. Connect a language model only through a validated proposal schema. No direct arbitrary tool execution.
7. Review and merge only after relevant CI and application tests pass.

The draft branch is not a production-ready assistant or a trained language model.
