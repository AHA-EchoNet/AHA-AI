# Local conversation experiment

On the 11.3 branch apply the patch from the repository root.
Use Python 3.11 with the standard library for the local source and reasoning trial.

    python knowledge/freeze_corpus.py freeze knowledge/examples/demo.jsonl --out /tmp/aha114 --demo
    python experiments/micro-1.0/aha_web.py /tmp/aha114 "$(cat /tmp/aha114/manifest.sha256)" --allow-demo

Open http://127.0.0.1:8765 and expand the conversation examples. For the optional
25-step synthetic model use the existing ALPHA_5.md launcher with --with-model,
torch 2.6 and the pinned upstream checkout. Select the draft checkbox explicitly.

    python -m unittest discover -s experiments/micro-1.0 -p test_academy_dialogue.py -v

Only local demo mode exposes dialogue. The browser resends the last single
source title or up to eight explicit statements. These are untrusted data.
The server repeats retrieval or reconstructs evidence on each request.
Memory confirmation remains separate. A new conversation drops context.

Try "Hva er fotosyntese?" then "Hva bygger du det på?". For reasoning use
"Kilde A (morgen, måling): Prøven er varm.", then
"Kilde B (kveld, anslag): Prøven er ikke varm.", then "Hva bør vi teste?".
Add "Kilde B (morgen, måling): Prøven er varm." and ask "Hva endret seg?".
The grammar accepts single-word identifiers and properties. A new claim
requires "Ny påstand". Free prose does not automatically become evidence.

Each explicit observation creates an ephemeral assessment in submission
order using Academy evidence, explanation, hypothesis, history, diagnosis
and follow-up logic. No durable journal is opened. Inputs are declarations,
not independent observations. The optional neural draft receives a short
conflict prompt and never changes the rule assessment. The HTTP tests use
a spy to check routing. The browser smoke test requires a real model.
