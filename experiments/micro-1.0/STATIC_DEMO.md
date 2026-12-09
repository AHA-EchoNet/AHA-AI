# AHA AI 1.8 — static browser demo

Build from the fixed synthetic fixture:
```
python experiments/micro-1.0/build_static_demo.py --out /tmp/aha-static-demo
python -m http.server 8765 --bind 127.0.0.1 --directory /tmp/aha-static-demo
```

The browser performs lexical search locally. For the supported role questions,
the build computes evidence from the same rules used by the Python assistant.
In the browser, “Hvem lukket?” finds the only supported source. “Hvem åpnet?”
shows competing source titles without an answer. Tap a title to narrow the
search without typing; the answer shows its exact quote and demo revision.
Unreadable and time-limited negative evidence do not become guessed answers.
Other questions still return possible excerpts rather than facts.

There is no server-side inference, account, stored conversation, external
request or production record. All fictional citations are labels, not outbound
links. The build uses only training-derived non-quiz excerpts from fixed
synthetic sources and their supported quotes; no exam answer bank or weights.
The separately built Micro demo keeps generated text off the source answer path.

### One file, without a local server

```sh
python experiments/micro-1.0/build_static_demo.py --out /tmp/aha-static-demo \
  --single-file /tmp/AHA-kildedemo.html
```

Open the HTML file in a browser. It bundles the source-only demo and does
not need a server, network or model weights. It uses a hash-based content
policy for its own scripts and style. File opening and the source selection
were tested in Chromium and tablet-size WebKit, not on a physical iPad.

The static-demo workflow builds a downloadable site ZIP. GitHub Pages must be enabled by the repository administrator before a public test URL exists. To publish, use the generated static site as the Pages artifact in an approved deployment workflow or copy it into a dedicated Pages publishing branch and select that branch in Settings > Pages. Do not publish the development repository root. Public demo only; never add reviewed private content or weights.
