# FM evidence ranker 9.1

The first 9.0 experiment (run 49737526101) completed 160 updates on 511,488 parameters. First-order accuracy improved 8/40 to 24/40; all-order correct remained 0/40. Every test answer remained order sensitive.

The follow-up reuses the Academy's existing candidate ranker, which scores each option independently instead of predicting A/B/C. Position invariance is a property of this architecture, not evidence that it understands the source. Two fixed seeds (42, 73), 300 updates for each of two matched arms (full evidence and source-free control). Inference-only passage removal is an additional control. The original corpus SHA-256 is pinned. A fresh 16-pair contrast-only exam from FM changes source evidence and the answer, while holding question and alternatives constant. Pair success requires both answers correct. It is deliberately designed after the first experiment and is not an independent real-world benchmark.

No private saves, model deployment, or canonical updates. The diagnostic reports results even if no improvement occurs.

## 9.1.1 import correction

Run 49738088488 generated both corpora successfully for both seeds but failed at importing the shared tokenizer before any model training. The experiment now resolves the repository knowledge directory explicitly. The workflow adds a no-training preflight for all task encodings, matched source-free contrast pairs, and oracle/fixed-answer metric controls. The original training budget, source commits, data split and evaluation protocol are unchanged.
