# AHA AI 2.9 — release quality gate

The 2.8 baseline is recorded in quality-baseline-2.8.json from actual
GitHub Actions logs. Passing software tests does not establish language
competence: the grammar validation was 26/84 exact matches (31.0%),
and the synthetic practice test was 0/32. These are different experiments
from the 136,960-parameter browser model, not its benchmark results.

A new release-gate job waits for the static build, numerical model parity
and both browser engines. It downloads the same model demo and checks
the exact file allowlist, mode markers, synthetic record IDs, basic CSP
markers, parity and all six browser checks. Browser reports bind to the
complete artifact through a SHA-256 fingerprint of sorted filenames and
file hashes. The report records the tested commit and individual file
hashes. It never marks production ready or publishes anything. It is an
artifact consistency and smoke-test gate, not a security audit, rights
audit or guarantee of answer correctness. GitHub CI reports are trusted
within the workflow, not signed attestations.

Production blockers remain: actual approved corpus and relations, an
independent final model evaluation, physical iPad testing and deployment
approval. No public Pages deployment is configured. The current release
candidate is a synthetic prototype only.
