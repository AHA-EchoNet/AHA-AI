# AHA Micro — FM 9.0 pilot

The FM export is pinned to commit `a38f70f045b8c91b9dab21f43fe362b09bb1b7e8` in Paradispartiet/HistoryGo-FootballManager. It generates 200 fictional reasoning cases by executing the existing game engines. AHA uses the Academy's existing Micro architecture, tokenizer, balanced answer-order variants, training loss and evaluation. It does not use a third-party language model or any live save. The training and evaluation families are disjoint, but task templates are shared; this is not an independent language benchmark.

The dedicated pull-request workflow generates and verifies the corpus, trains fresh model weights with 160 gradient updates, selects checkpoints only on validation, then reports before/after held-out accuracy including consistency across all six permutations. No performance claims until the artifact is verified. The checkpoint is research-only, not a replacement for the main AHA model. The existing private-beta API cannot accept arbitrary live FM snapshots; no new external API or credential is introduced.

Production integration remains contingent on model evaluation, a supported secure structured-context interface and separate deployment validation.
