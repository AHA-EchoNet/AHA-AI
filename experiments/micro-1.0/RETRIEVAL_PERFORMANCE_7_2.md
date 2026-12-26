# Academy 7.2 — verified retrieval performance

The local server retains a single parsed source index and precomputed
title/body token sets. Every knowledge request still reads the manifest,
checks its pinned digest and the manifest checksum file, then reads and
hashes the entire retrieval index. Cached objects are reused only for
the same validated corpus, mode and index digest. No question, memory,
response or model output is cached. Returned responses are deep-copied.
The server remains single-threaded and loopback-only. The cache does not
change source scope, ranking, ambiguity policy or the answer audit.
A modified source file fails closed rather than returning stale data.

Run the synthetic benchmark with:
```sh
python experiments/micro-1.0/retrieval_benchmark.py
```
It compares cached and uncached results across 100, 1000 and 5000
fictional index records, five repeats of four questions, alternating
the execution order. Every pair must have exactly equal responses.
Median times include disk reads, hashing, retrieval and answer audit;
they exclude model inference, HTTP, network and browser rendering.
Setup cost is measured separately. No production latency guarantee
or statistical significance is inferred. All fixtures are synthetic.
The cache trades increased RAM for less parsing and tokenization;
maximum practical corpus size remains unmeasured.

Touch controls, source-audit disclosure and safe-area-aware spacing
are prepared for mobile browser tests. Physical iPad testing and
private authenticated deployment remain separate. No change to
network exposure, permissions, corpus approvals or model training.
