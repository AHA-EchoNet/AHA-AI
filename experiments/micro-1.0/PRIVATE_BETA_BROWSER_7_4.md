# Academy 7.4 — private beta browser acceptance

The dedicated browser workflow runs Chromium and WebKit with touch enabled
at 390x844, 820x1180 and 1180x820. The isolated CI runner maps
aha-beta.test to loopback, generates a temporary CA and DNS-bound TLS
certificate, installs trust for that runner only, and runs the CI-only
HTTPS fixture on loopback port 443. The backend still binds to 127.0.0.1
on a separate port. Certificate checking remains enabled; the workflow
does not use ignoreHTTPSErrors or curl -k.

The browser test uses a public fictional test credential and the exact
bundled demo corpus. It checks unauthorized denial, actual authenticated
navigation, source audit, abstention, restricted features, correction
and follow-up of synthetic memory, deletion, clearing, no external page
requests and no browser storage. The test proxy forwards the browser
Origin unchanged and rejects repeated security headers. Only aggregate
test results are emitted. The fixture is not a deployable proxy and
must not be run on a shared production server. Temporary certificate
trust and keys are removed after the test.

Acceptance of this workflow demonstrates a simulated HTTPS browser
environment, not actual private routing or a physical iPad. A dedicated
host, trusted certificate, private network policy, operator approval and
physical iPad verification are still prerequisites. Never install this
test CA on a real user device. Do not expose the backend, enable real
personal data or publish an address based on these tests. No changes
to authentic corpus approvals, training or independent examination.
