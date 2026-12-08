# AHA AI 2.0 — integrated test candidate

Version 1.9 workflow 48111807179 built the complete static demo. Its trained
synthetic Small model had 136,960 parameters and a 2,882,177-byte JavaScript
weight file. The four PyTorch/JavaScript parity prompts matched all generated
token sequences; maximum absolute logit error was 0.0000012216688065613823.
The model-demo ZIP was 1,264,439 bytes. This validates the numerical port on
those prompts, not Norwegian competence.

2.0 keeps retrieval and experimental text continuation clearly separated.
The browser workflow tests the built site in Chromium and WebKit at phone,
tablet portrait and tablet landscape widths, including actual worker
inference, source lookup, unknown query, conversation clearing, horizontal
overflow, browser errors, local/session storage and external requests.
Screenshots are captured for review. This is browser-engine simulation, not
a physical iPad test. Test results must be checked before release.

The artifact contains only synthetic model weights and demo excerpts, never
exam answers or production corpus content. No account, remote inference,
conversation memory or production knowledge import. The generated text is
not a verified answer. No public Pages deployment is configured. To use the
site, download the model-demo artifact and serve its unzipped directory
locally as described in BROWSER_MICRO.md. A release candidate is not a
production assistant; real source approval and independently evaluated
language quality remain essential.
