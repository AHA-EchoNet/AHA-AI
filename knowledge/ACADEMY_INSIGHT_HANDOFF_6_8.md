# Academy 6.8 — local canonical insight review

The academy worksheet is not a source event or approved personal memory.
The local handoff rebuilds it from pinned History Go Git blobs, rechecks
the complete decisions, and requires a separate dated attestation for local
review of the selected case. No training or redistribution permission is
inferred. The current pilot selects one analytical and one claim-linked
paragraph, both anchored in the original review, from the same section.
The permission document contains worksheet_sha256, review_sha256, case_id,
use ("local_dialectical_review"), reviewer, basis, evidence_url,
evidence_sha256, reviewed_on, valid_until (empty if no expiration), and
local_review_allowed (true only after actual permission review). Hashes use
the worksheet fingerprint function. Neither the record nor the software
proves the legal basis or source truth.

```sh
python knowledge/academy_insight_handoff.py knowledge/academy-historygo-audit-6.6.json HISTORY_GO_CHECKOUT PRIVAT/fagverk-decisions.json PRIVAT/local-permission.json PRIVAT/handoff.json --confirm-local-review
node experiments/insight-bridge/academy-canonical-review.cjs CANONICAL_CHECKOUT PRIVAT/handoff.json EXPECTED_FILE_SHA256 PRIVAT/comparison.json
```

Use the exact canonical checkout specified by canonical-quality-pin.json.
The JS adapter invokes the existing canonical relation classifier and review
validator in an isolated local VM. It does not substitute academy paragraphs
for confirmed insights or fabricate approved corpus entries. It bypasses
production ingestion intentionally: the comparison is a teaching pair, not
a live user event. It does not invoke canonical retrieval or mutate memory.
Lexical overlap and conflict flags are only review signals.

Optionally supply a private decision file as the final CLI argument and a
new output filename. The file has handoff_file_sha256 and decision, where
decision is the exact canonical review schema (relation, reason,
incoming_quote, contribution, preserved, changed, alternative, open_question,
uncertainty). Suppression uses null for all six contribution fields. The
canonical module revalidates the selected source quote and rejects repeated
contributions. The resulting draft cannot authorize revision. Preserve the
original evidence and human assessment separately.

All artifacts remain outside Git; outputs are exclusive-create and mode
0600. File digests detect changes relative to a trusted local reference;
they are not signatures or proof that a reviewer really granted permission.
Rebuild the handoff from current original evidence before each new review;
the Node command checks expiry but does not contact an authority or detect
revocation. CI tests use synthetic decisions. The separate public Fagverket
inspection reads only pinned public files and prints aggregate counts, not
passages or decisions. No authenticated personal events, external model
calls, production integration or authentic model training have occurred.
