# FilmMaker AI 3.1 — private integration pilot

## Scope

FilmMaker AI lives in the shared AHA AI repository. The film workspace and language router coordinate the existing seven film specialist adapters, whole-scene proposals, film analysis and the revision journal. This is not the FilmWork 12 release.

The Node-only file store is a private local pilot, not an authenticated server or cloud database. It is not a browser module. No existing application storage is migrated by this change.

## Host integration

Use a private host-owned directory and a stable authenticated project ID. Initialize a project once with the actual film state. Supply the store's read and write functions to the film workspace and language router, and pass the store as journalStorage. The host remains responsible for authorizing each actor and action. Do not expose storage functions directly to untrusted callers.

A project and its journal are in one bounded JSON file. The file name is a hash of the project ID. Updates use an exclusive per-project lock, version checks and atomic rename. Journal writes check both project revision and journal version while holding the same lock. A new workspace can reopen existing files without losing the journal. Pending AI proposals and undo receipts remain process-local.

The directory must be trusted and on a local filesystem supporting exclusive creation and atomic rename. Files contain project data in plain text, with restrictive file permissions; this is not encryption. Backups, stale-lock recovery after a crash, directory fsync/power-loss recovery, cross-host transactions, authentication and retention/deletion policies are not provided. Do not use as production multi-user storage.

## Verification

Run the dedicated film suite:
```sh
node --test prototypes/action-engine/film-*.test.mjs
```

The file-backed integration test uses a temporary private directory, registers a baseline, previews and applies a real camera action, rechecks the findings, records a checkpoint, opens a fresh store and workspace, verifies persistent data, rejects stale writes, and checks project isolation. It does not render a film or run a browser. The separate FilmMaker AI workflow is independent of Music Studio browser tests; it does not replace the full AHA suite.

## Remaining integration gates

- Connect the actual host film state and authenticated project identity.
- Establish stable character and scene IDs and authoritative registered story threads.
- Add explicit user confirmation for edits and journal writes in the host UI.
- Choose production storage with atomic revision checks, recovery and appropriate access controls.
- Run film browser acceptance on the integrated private preview and actual iPad.
- Verify real video and audio before making film-quality claims.
