# AHA AI 4.0 — integrated alpha

3.9 verified: 5 successful workflow runs on commit 5a6868a1bf550d1222f51b1202b8cb5e66cc4c94, including 149 knowledge unit tests (48154779647) and 91 Micro unit/integration tests (48154779643). The existing static browser demo passed separately (48154779644). This is not a claim that the new local chat browser workflow passed.

The 4.0 local chat combines the Knowledge Engine, bounded Intent Engine,
explicit Memory Engine and optional source-conditioned Micro draft.
Knowledge Graph, semantic links and study reasoning also support bounded
follow-ups in the local synthetic dialogue (see below). They are not
unrestricted chat reasoning or a source of newly inferred facts.
The static browser prototype is separate from this Python server.

## Test with a fresh synthetic corpus

Install Python 3.11 and PyTorch 2.6 CPU for the optional model, then:

    python knowledge/freeze_corpus.py freeze knowledge/examples/demo.jsonl --out /tmp/aha-chat --demo
    python knowledge/aha_tokenizer.py fit /tmp/aha-chat --out /tmp/aha-chat-tokenizer.json --vocab 512 --allow-demo
    python experiments/micro-1.0/train.py /tmp/aha-chat /tmp/aha-chat-tokenizer.json --out /tmp/aha-chat-model --steps 25 --batch 4 --preset wide-long --allow-demo
    python experiments/micro-1.0/aha_web.py /tmp/aha-chat "$(cat /tmp/aha-chat/manifest.sha256)" --port 8765 --allow-demo --checkpoint /tmp/aha-chat-model/micro-best.pt --tokenizer /tmp/aha-chat-tokenizer.json

Open http://127.0.0.1:8765 on the same computer. Do not expose this service
on a public network. Without a checkpoint/tokenizer it runs source-only.

The new CI browser workflow uses a real server and freshly trained
synthetic model, Chromium and WebKit at three viewport sizes. It checks
source lookup, abstention, labeled draft (including context-limit
handling), memory confirmation, correction, history, forget, clearing,
no external HTTP requests, no browser storage and layout width.
It does not assess generated text quality. Memory suggestions are now
removed together with displayed memory answers after correction,
deletion or session reset, so stale confirmation buttons are not retained.
No physical iPad test, account persistence, reviewed training corpus,
independent final evaluation or deployment. 4.0 is an integrated alpha,
not a production beta. New browser workflow still needs to pass.


## Bounded knowledge connections in local dialogue

After one unambiguous source answer, ask «Hva henger dette sammen med?» or
«Hva bør jeg lære først?». The local chat rechecks the frozen retrieval index,
uses the existing graph and, when explicitly configured, the semantic link and
study reasoning engines. Graph metadata shares a review group or canonical fact
ID; that is NOT proof of a semantic or causal association. A semantic connection
must come from a validated existing bundle for that exact corpus. Directed
prerequisites alone form a documented learning sequence. A follow-up «Hva bygger
du det på?» replays the relation/learning-plan source evidence for that anchor.
Ambiguous anchors, absent evidence, invalid/stale bundles and cycles do not
produce a factual answer. No external inference or model is invoked.

For a local synthetic fixture only, optionally add
`--semantic-demo-bundle /path/to/links.json` to the source-only command. The
file must be an `aha-semantic-links-v1` bundle pinned to the frozen corpus ID,
with approved synthetic fixture links, exact spans/hashes from both endpoints,
and explicit reviewer and rationale. The browser cannot upload or approve
links. Without a bundle, only metadata candidates are shown with an explicit
warning; no registered learning sequence is invented. Private beta cannot
activate this option. No real links or corpus are approved by these tests.

## Bounded insight dialogue (existing Insight Engine V2)

With the existing optional `--insight-demo-root` pointing to the exact pinned
AHA-EchoNet checkout and `--allow-demo`, enter «Vis en innsikt» or «Vis en
tverrfaglig innsikt» in the ordinary chat. The existing synthetic reading-event
and reasoning preview adapters execute the canonical V2 quality gate and
relation classifier at the pinned revision. «Hva bygger innsikten på?»,
«Hva er usikkert?» and «Hvordan kan vi teste det?» replay the matching
checked synthetic example, preserving source IDs, digests, uncertainty,
open questions and authored hypotheses. «Vis en gjentatt observasjon» shows
the existing duplicate-suppression example without inventing a novel insight.
The existing «Tenk videre» button now opens the same dialogue context.

Only fixed server-selected modes and follow-up intents enter the bridge;
no arbitrary user prompt, memory, conversation or real source is ingested.
The authored examples are not generated insights, independently confirmed
causal claims or approval to persist or deploy. No model is called. New
factual questions reset the insight dialogue; it can also be closed with
«Avslutt innsiktsøvelse». The private beta cannot activate this pilot.

For the actual local integration tests, set `AHA_INSIGHT_UPSTREAM` to the
pinned checkout and run `python -m unittest test_academy_dialogue test_aha_web`
from this folder (set `PYTHONPATH=../../knowledge:.` if needed). When the
checkout is absent, the upstream-backed tests skip; the routing and disabled
demo controls still run. The upstream bridge checks exact Git blob identities.
