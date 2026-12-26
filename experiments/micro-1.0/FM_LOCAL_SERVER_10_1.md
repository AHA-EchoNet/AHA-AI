# AHA FM 10.1 — same-device connection preview

Run locally from the AHA repository with Python and the existing CPU PyTorch runtime:
```sh
python experiments/micro-1.0/fm_local_server.py --origin http://127.0.0.1:8099
```
Replace the example origin with the exact origin of the trusted FM page (no path). Optionally add `--checkpoint /path/to/fm-promise-classifier.pt` using the 9.4 relational research artifact. The server generates a fresh token at startup. Paste the token in FM's local AHA panel, choose a player and explicitly click the analysis button.

The server listens only on 127.0.0.1:8766. It accepts only one bounded JSON POST route with exact Origin, loopback Host and temporary bearer token; CORS preflight only for the configured origin. No cookies, request logs, storage, arbitrary commands, save writes or external network calls. Do not reverse-proxy or expose it. The token is readable by scripts on the trusted page, so use only a trusted FM origin. Browser local-network policies may still block requests; use the existing file export in that case. The service must be on the same device as the browser; this is not an iPad-to-desktop or public cloud connection.

The cross-repo test runs real HTTP requests using actual synthetic engine packets and a reproduced trained classifier. It checks authorization, origin, DNS rebinding Host, body size and JSON schema, authority retention and rejection before inference. This is bounded diagnostic inference, not conversational language generation. The existing AHA beta API is unchanged.
