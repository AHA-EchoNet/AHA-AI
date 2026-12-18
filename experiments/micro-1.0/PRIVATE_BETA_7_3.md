# Academy 7.3 — single-operator private beta access pilot

Status: access gate implemented, no remote deployment. Synthetic bundled
demo corpus only. No model, authentic archive, reading or insight demo in
this access pilot. Memory is ephemeral; use fictional information only.

## Architecture and operator prerequisites

iPad browser -> privately reachable HTTPS reverse proxy -> 127.0.0.1 AHA.
Use a dedicated DNS hostname, a trusted TLS certificate, a private
network/access policy limited to the single authorized operator, and a
trusted proxy on the same host as AHA. Never expose the Python HTTP server,
proxy over public HTTP, publish via a public tunnel, or enable public
registration. Do not use the example hostname as a real destination.
The proxy must preserve the exact configured Host and browser Origin,
Authorization and X-AHA-Request, reject duplicate security headers, disable
access/body/credential logging and caching, and enforce request limits.
It must not manufacture Origin or use forwarding headers as authentication.
The application does not itself verify that the external hop uses TLS;
the operator must establish and independently test this boundary.

## Local provisioning (example paths)

Create a private directory outside every Git checkout with mode 0700.
Replace HOSTNAME with the dedicated, privately reachable HTTPS DNS name
(no scheme or port). Run on the intended host:

```sh
python knowledge/freeze_corpus.py freeze knowledge/examples/demo.jsonl --out PRIVAT/demo-corpus --demo
python experiments/micro-1.0/private_beta_access.py HOSTNAME PRIVAT/beta-config.json PRIVAT/beta-credential
python experiments/micro-1.0/aha_web.py PRIVAT/demo-corpus "$(cat PRIVAT/demo-corpus/manifest.sha256)" --allow-demo --private-beta-config PRIVAT/beta-config.json
```

The credential file contains the single username and randomly generated
256-bit password. Read it locally and transfer via a trusted password
manager; do not paste it into chat, URLs, Git, shell arguments or logs.
The configuration contains only its SHA-256 digest. Both files require
mode 0600 and cannot be overwritten by provisioning. Startup recreates
the bundled demo fixture in a temporary directory and checks the pinned
manifest ID, not merely the demo label.

When the private HTTPS proxy is configured and verified, open the actual
HTTPS URL in Safari. Browser HTTP Basic authentication prompts for the
credential. All GET/POST routes require it; POST also requires the exact
HTTPS Origin and X-AHA-Request header. Browser assets and corpus info are
not available without authentication. Local alpha remains unchanged when
the opt-in flag is absent.

## Acceptance and revocation

Before any real user data: test from a physical iPad over the restricted
network, check certificate and hostname, verify unauthenticated access
fails and other origins are denied, then complete a synthetic conversation
and memory deletion. Stop proxy and server on failure. To revoke the
shared credential, stop service and proxy, provision fresh files at new
private paths, restart with the new configuration and discard old
credentials securely. Restart clears all in-memory sessions. Basic
authentication has no dependable application logout and may be cached by
the browser; "Ny samtale" clears conversation, not access credentials.
No individual account identity, durable encryption, MFA or audit service
is implemented. Do not promote to production or admit personal data.

CI uses only fictional credentials and a loopback TLS test proxy with a
locally generated, client-trusted certificate. The fixture verifies the
transport and authorization interaction, not a real DNS/proxy deployment,
physical iPad, or the external network policy. No secrets are printed or
published. Authentic rights review, training and independent exams remain
open.


## Academy 7.5 — simpler launch and operator-side verification

The new local launcher prepares the exact bundled fictional corpus in a
temporary directory and removes it on normal shutdown. It still needs a
separately configured private HTTPS proxy. Use the configuration created
by the credential provisioning command above.

```sh
python experiments/micro-1.0/private_beta_launch.py PRIVAT/beta-config.json --confirm-private-proxy
```

From an authorized computer with the real hostname and certificate trust
already configured, run the preflight against that exact hostname:

```sh
python experiments/micro-1.0/private_beta_preflight.py PRIVAT/beta-config.json PRIVAT/beta-credential --confirm-configured-endpoint
```

The preflight uses normal CA and hostname validation and TLS 1.2 or newer,
does not follow redirects, checks no-store responses, denies anonymous
access to four protected routes, verifies the pinned demo and rejects a
cross-origin request. It reads the private credential file rather than
taking the password on the command line. It does not create a memory
session, change deployment, or print response bodies. Run it only after
independently establishing the private network boundary. Its success is
not proof of network isolation, browser logout, or physical iPad access.
The test suite uses fictional credentials and simulated HTTP responses
for the operator probe, separately from the existing local TLS test.
