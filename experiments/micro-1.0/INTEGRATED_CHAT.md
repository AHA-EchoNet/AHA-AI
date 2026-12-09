# AHA AI 4.0 — integrated alpha

3.9 verified: 5 successful workflow runs on commit 5a6868a1bf550d1222f51b1202b8cb5e66cc4c94, including 149 knowledge unit tests (48154779647) and 91 Micro unit/integration tests (48154779643). The existing static browser demo passed separately (48154779644). This is not a claim that the new local chat browser workflow passed.

The 4.0 local chat combines the Knowledge Engine, bounded Intent Engine,
explicit Memory Engine and optional source-conditioned Micro draft.
Knowledge Graph, semantic links and reasoning remain separate tools
and the fixed study demo; they are not unrestricted chat reasoning.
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
