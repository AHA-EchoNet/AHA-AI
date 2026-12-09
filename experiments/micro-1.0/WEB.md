# AHA AI 1.7 — local browser prototype

From the repository root, prepare the existing synthetic fixture and launch:

```sh
python knowledge/freeze_corpus.py freeze knowledge/examples/demo.jsonl --out /tmp/aha-browser --demo
python experiments/micro-1.0/aha_web.py /tmp/aha-browser "$(cat /tmp/aha-browser/manifest.sha256)" --allow-demo
```

Open http://127.0.0.1:8765 on the same computer. The server binds to loopback only. The page uses no external scripts or AI APIs. Questions are independent searches, not conversation memory. The browser displays source excerpts and links, abstention, and (if matching model files are supplied using --checkpoint and --tokenizer) separately labeled experimental Micro output. Conversations are kept only in page memory and can be cleared. The local server does not log questions. No public hosting, account integration, or real AHA corpus is included. This is not a hardened production web service; do not expose its port publicly. The local loopback checks and request limits do not replace authentication or production privacy review. Use the trusted manifest ID. No answers are verified by a generative model.

Run the HTTP integration tests with:
```sh
python -m unittest discover -s experiments/micro-1.0 -p test_aha_web.py -v
```
The existing smoke workflow discovers these tests automatically. Browser layout and iPad interaction still require manual or browser-based validation.
