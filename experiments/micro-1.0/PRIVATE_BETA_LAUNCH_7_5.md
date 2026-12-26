# Academy 7.5 — private beta launch and acceptance

The first certificate-validated browser run passed all three Chromium
viewports; WebKit timed out waiting for the application's startup status.
Run 49040308050 is the evidence. No Safari pass was inferred from Chromium.
The revised smoke test observes native requests rather than intercepting
them, keeps hostname-scoped test credentials, and reports only fixed route
labels/status codes and synthetic startup state on failure. This change
tests the authentication-interception hypothesis; it is not yet a confirmed
root cause. The existing CSP remains active. No TLS or access check is relaxed.

## Local operator setup

Use a trusted checkout and the separate private HTTPS/network prerequisites
in PRIVATE_BETA_7_3.md. Generate the random credential outside Git using
private_beta_access.py as described there. The new launcher creates and
verifies the pinned bundled corpus automatically:

```sh
python experiments/micro-1.0/private_beta_launch.py PRIVAT/beta-config.json --confirm-private-proxy
```

This starts only the loopback backend. It makes no network deployment,
DNS change or certificate installation and has no production proxy.
The acknowledgement is not proof of network configuration. The synthetic
corpus is temporary; normal shutdown removes it and all in-memory
conversation state. Stop the backend and proxy before credential rotation.
The existing local alpha launcher remains separate.

## Release checks

- Dedicated access/launch tests pass at the selected release revision.
- Chromium and WebKit both complete the six HTTPS viewport scenarios.
- Regular knowledge, model, insight and local chat tests pass at that revision.
- Human code/security review and a real private host/proxy/network policy.
- Physical iPad acceptance: trusted certificate, authorized access, denial
  without credentials, conversation, correction, follow-up, deletion, reset.
- No real personal data or authentic corpus before separate approval.

The first three checks can be exercised in GitHub CI. The last three
require independent operator verification; this repository does not contain
a working private endpoint or actual credentials. Authentic model training
and independent evaluation remain separate and are not claimed.
