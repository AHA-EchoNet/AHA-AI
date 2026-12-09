# AHA AI 5.0 Alpha — local integrated launcher (2026-12-09)

The 4.9.9 revision 69b983e44da65886bc59d962e71e5c06ae7b07a0
passed all eight recorded CI runs. Knowledge 165/165 (48266536682),
Micro 127/127 (48266536657), Insight 29/29 (48266536857), Chromium
and WebKit three viewports each (48266536676). Static demo also
passed (48266536726). These are technical results, not a competence
or release attestation. PR #1 is still a draft.

## Run locally

Use Python 3.11 and Node 22 and a trusted local AHA-EchoNet checkout
with the two pinned upstream modules from revision
007f27cccf76a4a9aff5c49681a944009798c6d0. The upstream adapter
checks the actual Git blob hashes. No download is performed by
the launcher. Use a local checkout of the AHA-AI development branch.

    python experiments/micro-1.0/alpha_launch.py --upstream /path/to/pinned-upstream

Open http://127.0.0.1:8765 on the same computer. Rules, knowledge,
explicit session memory, reading lab and fixed synthetic Insight
preview are enabled. No torch needed for the rule-only launch.
For the experimental draft generator, install torch 2.6.0 and add
--with-model. This trains the same tiny synthetic smoke-test model
from scratch, 25 steps, not a production model. The demo corpus
identity is pinned to the actual previously verified hash.
Both corpus and optional weights use a temporary directory
and are removed on normal exit/Ctrl+C; abnormal termination may
leave temporary files. No credentials, cloud services, account
integration or private-source import. Loopback only. Not reachable
from an iPad on another device; physical iPad test still pending.

The new launcher is used by the integrated browser CI workflow.
Three unit tests: corpus identity, no overwrite, explicit training
opt-in, temporary cleanup, invalid options. New run results pending.

## Beta remains blocked

- Approved real corpus and training on it.
- Independent real-world evaluation and human usefulness review.
- Learned model robustness across seeds, correct abstention and extraction.
- Real source-event Insight integration, not merely a fixed preview.
- Physical iPad and explicit release approval.

No beta label, automatic promotion, merge or deployment. Next
priority: define and implement a user-controlled source-event route
that reuses the canonical AHA Insight Engine without treating chat
replies or unreviewed candidates as canonical evidence.
