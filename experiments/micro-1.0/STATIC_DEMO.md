# AHA AI 1.8 — static browser demo

Build from the fixed synthetic fixture:
```
python experiments/micro-1.0/build_static_demo.py --out /tmp/aha-static-demo
python -m http.server 8765 --bind 127.0.0.1 --directory /tmp/aha-static-demo
```

The browser performs lexical search locally. No server-side inference, accounts, stored conversations, external requests or production records. All links to fictional sources are replaced by demo labels. The build exports only training-derived non-quiz excerpts; no answer bank or weights. It is a search prototype, not the Micro model. The original local Python server remains available.

The static-demo workflow builds a downloadable site ZIP. GitHub Pages must be enabled by the repository administrator before a public test URL exists. To publish, use the generated static site as the Pages artifact in an approved deployment workflow or copy it into a dedicated Pages publishing branch and select that branch in Settings > Pages. Do not publish the development repository root. Public demo only; never add reviewed private content or weights. The build has JavaScript and Python tests but Safari/iPad visual testing remains outstanding.
