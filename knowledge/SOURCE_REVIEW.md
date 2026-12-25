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

### History Go quiz sets: canonical Knowledge identity preflight

When a pinned History Go quiz release is accompanied by its canonical Knowledge
snapshot, use the existing `prepare` command with both options:

```sh
python knowledge/source_review.py prepare PATH_TO_QUIZ_JSON \
  --adapter quiz_sets --repo Paradispartiet/History-Go \
  --revision FULL_40_CHARACTER_SOURCE_COMMIT \
  --path data/quiz/SUBJECT/SETS_FILE.json \
  --canonical-snapshot PATH_TO_LOCAL_DATA_KNOWLEDGE \
  --canonical-lock PATH_TO_SNAPSHOT_LOCK_JSON --out PENDING_REVIEW.json
```

The lock is a local, read-only integrity inventory, not a new Knowledge registry.
It has format `aha-historygo-knowledge-snapshot-v1`, the exact repository and
commit, `registry_files` keyed by paths relative to `data/knowledge`, and
`quiz_files` keyed by full repository quiz paths. Each entry has the verified
`sha256` of the exact bytes and the Git `git_blob_sha`. The preparer checks the
actual supplied bytes against the lock; the lock itself must come from a verified
source capture. It requires `knowledge_manifest.json`, the global unit file, and
every `subjectCanonicalRegistries` unit file declared by that manifest.
Full-subject and scoped supplemental ownership must not overlap the global
registry. Do not assume the global file is the entire canonical corpus.

The pending queue keeps the existing source quiz ID, primary and all Knowledge
unit IDs, exact registry locations and upstream editorial statuses, and marks
missing, duplicate, ambiguous or inconsistent identities as held. A ready
identity is merely ready for factual and rights review. It does not prove truth,
redistribution permission or model-training authorization. The existing pending
approval flags and canonical fact-ID field remain unset; the enriched preflight
queue is rejected by the importer until a later explicit verified approval
workflow exists. No canonical identity is minted by the preflight.

### Reviewed natural questions for private source-only retrieval

An original `local_editorial_summary` may optionally carry
`reviewed_questions`, a small list of separately checked Norwegian
questions that the exact same summary directly answers. These are not new
facts, a synonym register, training examples, or a license to synthesize
new answers. The importer accepts 1–12 unique single questions with a
terminal question mark and rejects malformed text. The original scoped
authorization, exact canonical fact reference, and source locator remain
required.

The existing source-first assistant tries an exact reviewed question
(case/spacing and optional final question mark are normalized), then
replays the same source-selection and citation audit. All provenance
bindings must support the reviewed wording. Conflicting eligible records
fail closed, including collisions with a literal subject title. Follow-up
context may replay that same verified source, but cannot supply evidence
or authorize a new causal claim. Unknown paraphrases still fall back to
candidate retrieval or abstention, not a guessed verified answer.
Comparisons retain the existing two-source comparison contract.

This optional field is only for private local-retrieval editorial summaries
with factual review and no training or redistribution authorization.
It must not be used to export the underlying external source, approve a
full upstream claim that was only checked in part, or report open-domain
language understanding. Synthetic regression fixtures are deliberately
not authentic knowledge.

### A complete reviewed paragraph and same-source navigation

An explicit private-only editorial summary may additionally set
`reviewed_paragraph: true` inside `local_editorial_summary` alongside
`reviewed_questions`. The reviewed content must be one plain paragraph
containing 2–4 complete sentences (up to 1,200 characters). The editor
must check the whole definition, mechanism, scope and limitations against
the stated source, not merely approve an isolated sentence. On answering,
AHA returns the complete paragraph unchanged and replays the audited match;
it does not silently discard qualifications. Every citation must carry
the same local editorial paragraph review. Existing one-sentence content
and the ordinary (non-local) source contract remain unchanged.

From a verified local answer, “Vis andre notater fra samme kilde” traverses
the existing knowledge graph using only an exact shared source URL and
revision. The browser displays the original and associated source notes
as provenance, not newly inferred or reviewed semantic/causal relations.
A prior answer must replay with its exact evidence identity; forged state,
another topic, a different source revision, or no prior source cannot
supply the connection. A result does not authorize a training export,
new fact, or public redistribution.

### Navigation for unreviewed wording

When a direct local answer cannot be extracted, the existing retrieval layer
can suggest already reviewed paragraphs based on conservative word overlap
across titles, reviewed questions, and their source-bound text. A single
word must identify one eligible topic and appear in its title or a reviewed
question. A body-only hit needs at least two distinct non-generic words, including one rare word in the eligible index. Common terms and limited Norwegian noun inflections are normalized;
this is lexical candidate ranking, not semantic equivalence or a verified
answer. Older source types retain their existing lexical fallback.

The candidate response has no answer or reusable conversation binding. A
reader may fill the question field with the exact topic title; sending it is
a separate explicit action and triggers the existing exact-source audit.
Ambiguous and needs-review results are not overwritten, and comparisons
retain their existing contract. No authorization, fact identity, external
source rights, or model training status changes.

### Explicit, local semantic proposals

A local pilot can optionally load a server-configured pending semantic-link bundle
using `--local-pending-links` and `--local-pending-sha256`. The bundle must be
pinned to the reviewed local corpus and contain only unapproved, source-bound,
symmetric proposals. During an audited source conversation, ask «Vis foreslåtte
faglige forbindelser». Each proposed connection remains visibly pending; the
user can explicitly compare the two original texts. No proposal becomes an
approved fact, training example, permanent graph edge or canonical write.

When both exact source descriptions are compared, the server may show a
single previously registered local proposal for that pair. The original
passages and the provisional rationale are separate. A follow-up replays
both source hashes and the proposal hash; changing either invalidates
the prior context. Multiple proposals for the same pair do not produce an
automatic synthesis. The proposal carries no approval, truth or write
authority, and remains separate from the reviewed synthetic contrast.

### Explicit source-bound named location
The existing verified extraction route now accepts a narrowly bounded, literal
location statement about a named subject when the question explicitly refers
to the source text, log or list. It replays the exact supporting sentence;
it does not infer a current position, address, route or identity from a
similar name. A room label requires recorded room context, and an assignment
must not be interpreted as observed physical presence. Conflicting or partial
names, unsupported qualifiers, unexplained extra sentences and multiple
candidate records trigger abstention. No model-generated claim is approved.


### Explicitly reviewed limitations in local source conversations

A local editorial paragraph may optionally carry a `reviewed_limit` in its
existing `local_editorial_summary`. An editor must choose one or two complete
final sentences that state an actual scope, methodological, or causal limit.
The text must exactly match the reviewed paragraph; it may not be edited,
inferred, or automatically assigned to the final sentence of every note.
All citations must explicitly agree, and a conflicting same-title source
fails closed. The full paragraph remains the cited evidence.

Direct questions such as `Hva er begrensningen ved «Emnets tittel»?` and
bound follow-ups such as `Hva beviser dette ikke?` use the same verified
reader, audit and replay path. The latter revalidates the prior exact source
fingerprint and replays the limit extraction. Unannotated sources, multiple
source contexts and changed/forged bindings do not produce new assertions.
This is a bounded editorial source reflection, not a generated inference,
independent truth verification, or permission to train on the note.

### Explicit source-scoped polarity and disagreement

The existing source reader can answer narrowly scoped Norwegian yes/no
questions about a literal possession or property recorded in the source.
It distinguishes affirmative, explicitly negative, and explicitly unresolved
statements. Absence of a matching statement is not negation or uncertainty.
The exact identified subject, object or property and complete declaration
must agree; unsupported conditions, partial identities and competing
contexts cause abstention. No claim about a current real-world state follows.

When exactly two otherwise admissible source records explicitly give
opposite answers to the same scoped question, the reader displays both
source statements with separate support and opposition labels, without
choosing one or pretending that the sources are independent. Additional
unresolved or ambiguous records prevent this result. Follow-ups replay
both source fingerprints; a forged context or changed evidence invalidates
the binding. This is bounded source interpretation, not general Norwegian
reasoning or permission to train, approve, or publish a claim.

### Exact editorial yes/no/undetermined questions

An existing local editorial paragraph can carry at most eight explicit
`reviewed_polarities` entries, each with `question`, `answer` and `span`.
The question must be a bounded registered Norwegian yes/no question and
must not duplicate an ordinary reviewed question. The label is one of
`Ja.`, `Nei.`, or `Uavklart.`. The span must consist of one to three
complete contiguous sentences of the same paragraph, without rewriting
or dropping qualifiers inside a sentence. Every citation must agree on
the exact label and excerpt. Competing same-title records or other
matching question records cannot be silently discarded.

This is deliberately an editor-registered source interpretation: answer
with the label and exact excerpt, retain the complete paragraph as
evidence, and replay selection and provenance on follow-ups. In this
route, «Uavklart» means the reviewed source does not decide the specific
claim, not that the claim is false or necessarily unresolved in the
world. Altered questions remain unregistered; no semantic expansion or
model draft is implied. Local-retrieval-only rights remain unchanged.

### Explicit comparison of two reviewed limitations

After an audited comparison of two local subject notes, ask
`Vis begrensningene i begge kildene` or
`Hva kan vi ikke slutte av disse to kildene?`.
The existing comparison replay verifies both exact evidence fingerprints and
the topic scope. The response returns both separately attributed limits only
if every citation in each note agrees on its exact reviewed suffix. The
original full evidence remains available in the existing source details.
A missing or conflicting limit, altered context, ambiguity about which source
is meant, or a polarity conflict cannot yield a new combined claim.
The two limits state what the notes do not establish; they are not an inferred
alternative explanation, a validated causal conclusion, or a change to the
canonical corpus. No new source permissions or model training are granted.


### Proposed alternative explanations, bound to a reviewed pair

An existing *pending* local semantic link may optionally contain an
`investigation` object with a bounded original hypothetical scenario, exactly
two distinct alternatives and the observations that would support investigating
each, a discriminating comparison, and an explicit limit. This is an editorial
research proposal, not a source quotation, approved relationship, or inferred
causal claim. It does not grant rights or training permission.

In the existing comparison conversation, users can select "Undersøk alternative
forklaringer" or ask "Hvilke alternative forklaringer kan vi undersøke?".
The service replays both exact frozen source records, scope and the complete
pending relation fingerprint. It returns the explicitly authored proposal only,
separately from evidence and with both passages available. Missing, ambiguous,
changed or forged relations do not produce an investigation. No free-form model
generation or canonical write is involved.


### Different actual source results and revisions

An existing pending local semantic link may additionally carry a bounded
`evidence_assessment` for two reviewed passages. The explicit classification
distinguishes a revision, different methods, different definitions, and
unresolved tension. Every observation must be exactly one complete sentence
from its corresponding reviewed note, tied to the exact source revision
across citations. The comparison, revision interpretation, limitation and
next check are original editorial analysis, not independently verified facts.

Ask "Hva er forskjellen i kildenes faktiske resultater?" or
"Hva endrer den nye kilden?" after comparing the two subjects. Both exact
evidence fingerprints, scope and pending-relation fingerprint must replay.
A missing or forged comparison produces no assessment. The displayed answer
keeps each observation attributed, leaves conflicting results intact, and
does not select a winner, overwrite the source, canonize, or train on it.


### Local comparison with additional evidence
A pending local pair with an explicitly reviewed evidence assessment may reference
one additional distinct reviewed local-only subject note. Its full text digest,
exact complete observation, source revision and URLs are validated with the
existing corpus and pair. Dialogue replays the original pair before displaying
the third note and separate editorial comparison, what changes, what remains,
and next check. The follow-up view binds this third source digest; source replay
preserves all three, while an explicit pair-only assessment returns to the
original two. Neither the added evidence nor the editorial update constitutes a
new canonical fact, approved inference, model dataset, independent validation,
or permission to make a production write. A stale source, relation, scope, or
third-source view must cause abstention.

### Local numeric comparison

Existing pending semantic links may optionally bind two or three numeric observations
to the exact full sentences in the existing pending evidence assessment/update.
The editor explicitly identifies the exact number+unit span, quantity, target,
reference, kind, method, version, and whether the value is rounded. This is
**not** automatic source interpretation or independent factual verification.
The private server computes Decimal point-value differences only for identical
annotated quantity, target, reference, unit and kind. Different methods and
editions are displayed, not silently treated as identical evidence. Incompatible
pairs have no calculated difference. Percentage-point differences are labeled
as such; rounded estimates are labeled approximate. No statistical significance,
causality, forecast, source ranking, canonical write or training approval follows.
The complete original notes and source identifiers are retained, and every
follow-up replays the same pair (and third source if selected).
