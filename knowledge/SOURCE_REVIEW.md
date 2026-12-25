# AHA AI 2.1 — controlled source intake

The repository's real sources require rights review. History-Go and AHA-EchoNet
have proprietary notices at the previously inspected pinned revisions:
- https://github.com/Paradispartiet/History-Go/blob/af12403f0c73efc2d7f88f6467f8ec7776e3b9c7/PROPRIETARY.md
- https://github.com/EchoNetAHA/AHA-EchoNet/blob/11ecfd1d73d765bdf0b563867d28d46390ed65ab/PROPRIETARY.md

Skrivekunstakademiet separates its own teaching models from source-based
history. Its README is not a license to redistribute or train on all content.
No real source text or approvals have been copied into AHA-AI.

Prepare a private local review queue from exact source bytes at a pinned
revision:
```
python knowledge/source_review.py prepare SOURCE.json --adapter language --repo EchoNetAHA/AHA-EchoNet --revision FULL_COMMIT_SHA --path knowledge/sprakbibliotek/intake.nb.json --out /tmp/review.json
```
Supported adapters: language, writing, place, fagverk, quiz_sets, quiz_cards.
The generated queue contains IDs/ranges and hashes, not source text; all
approval flags are false. For writing, heading-delimited ranges are suggestions
only. Review exact source, rights and third-party terms, privacy, provenance,
canonical facts and semantic grouping. A named authorized reviewer must fill
the rights and reviewer fields and explicitly set all three flags for each
selected record. Do not publish review files containing internal information.

```
python knowledge/source_review.py import --pair SOURCE.json REVIEW.json --pair OTHER.json OTHER-REVIEW.json --out /tmp/aha-reviewed-corpus
```
The batch tool skips untouched entries, rejects partial approval and stale
hashes, delegates to existing source adapters, and freezes a single reviewed
corpus with cross-source fact/split checks. A production corpus requires
train, validation, test and held-out quiz rows. The software validates
metadata, not a person's actual authority; a real rights decision is still
required. No deployment or training is triggered by this command. Keep all
source snapshots and reviewed output outside the public repository.

## Optional pinned Fagverk claim registry (8.2)

Use the same chapter's exact claims.json snapshot from the same History Go
revision as the source module. Pass it to the existing pending queue:
```
python knowledge/source_review.py prepare MODULE.json --adapter fagverk --repo Paradispartiet/History-Go --revision FULL_SHA --path data/fagverk/SUBJECT/CHAPTER/01-grunnlag.json --claim-registry CLAIMS.json --out PRIVATE/queue.json
python knowledge/source_review.py import --fagverk-pair MODULE.json PRIVATE/queue.json CLAIMS.json --pair OTHER.json OTHER-REVIEW.json --out PRIVATE/corpus
```
The older pair-only workflows remain valid. A registry-enabled review must
supply the same registry bytes again at import; its exact descriptor and
per-paragraph registered links must match. The metadata includes the
registered source label, publisher, URL, locator and claim ID, not external
claim text. A concept with no claim IDs gets no invented references.
Registered editorial status and matching section IDs are not proof that
each sentence in a paragraph follows from each source. Reviewers still
must examine factual accuracy, rights, privacy and canonical fact grouping
independently. No training, redistribution or public approval is inferred.
