# Academy 7.6 — browser login and explicit logout

The 7.5 HTTPS browser tests passed on Chromium and WebKit, at all three
viewports, using the original Basic authentication access gate. The
operator preflight and launch/access suite passed 16 tests. This is not
physical iPad verification.

The new optional browser flow is separate from operator Basic access.
After the private HTTPS proxy and network boundary have been established,
open the configured HTTPS hostname with path /login. The login page
contains no private corpus or memory. Submit the locally provisioned
username and access key. Only the exact HTTPS Origin and hostname are
accepted. The server returns a fresh in-memory, 256-bit opaque session
cookie with Secure, HttpOnly, SameSite=Strict and Path=/; it expires
after 30 minutes (absolute, not sliding). Only one browser login is
active per backend. A successful new login, logout or detected expiry
invalidates the previous session and clears all backend memory sessions.
The operator Basic credential remains valid independently until rotated;
browser logout does not revoke that credential. The browser flow does
not put passwords or cookies in localStorage, sessionStorage or URLs.

The operator's private proxy must also forward Cookie and Set-Cookie,
preserve origin, reject duplicate security headers and disable request
body and credential logging. The proxy must be deployed separately.
The new browser tests exercise both Basic and form login with the
fictional CI credential, including cookie revocation. Unit and HTTP
tests cover expiry, rotation, invalid credentials, foreign origins and
memory invalidation. Passing previous tests does not establish that the
new form flow has passed; consult the new CI results.

The beta remains single-operator and synthetic-only. Do not use real
personal data. It is not an account system or production authentication
service. No actual hostname, proxy, private network, physical iPad test,
authentic corpus approval or model training was created by this change.
