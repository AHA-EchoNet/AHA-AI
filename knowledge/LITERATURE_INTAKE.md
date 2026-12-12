# Authentic language intake 1.4

Source: https://www.nb.no/sprakbanken/ressurskatalog/oai-nb-no-sbr-81/
The catalogue describes about 380 TEI P5 works in a 36.9 MB archive, dated
2023-01-19, and reports CC Zero. Archive:
https://www.nb.no/sbfil/tekst/20230119_bokselskap.no.tar.gz

The actual archive has not been downloaded, hashed or inspected. The adapter
is a conservative first implementation, verified only with synthetic fixtures
until an authorized local archive is available. The catalogue is not blanket
work-level permission. Review rights, textual editions, privacy, language,
provenance and overlap with NCC. Record exact SHA-256 and keep the review
and exports outside Git. No automated network retrieval.

After authorized local acquisition:

```sh
python knowledge/literature_intake.py prepare /local-private/20230119_bokselskap.no.tar.gz --out /local-private/literature-review.json
python knowledge/literature_intake.py export /local-private/20230119_bokselskap.no.tar.gz --review /local-private/literature-reviewed.json --out /local-private/literature-reviewed.jsonl
```

Prepare does not extract tar members to disk. It checks paths, member types,
duplicates and byte limits. It reads UTF-8 TEI P5 body paragraphs and verse
lines, excludes notes and front/back matter, and skips ambiguous editorial
variants or oversized/short passages. Unsupported XML is recorded by error
class, not copied into review files. This is intentionally lossy and should
be evaluated against representative real documents before scaling. The
metadata queue lists passage index, size and SHA-256, not the text.

For each selected work, a named authorized reviewer enters title, canonical
author_id and work_id, written language, source URL, rights, group_id, selected
passage indices and all three explicit approval flags. Identical author IDs
must use the same group; reviewers must resolve author aliases, editions,
translations, shared passages, and cross-dataset overlap before freeze.
The group is assigned by existing split_for; do not choose groups to obtain
desired evaluation scores. Export re-derives the inventory from the archive,
rejects partial approvals and stale hashes, and outputs only selected
records in the existing Knowledge JSONL format. No standalone corpus or
model training is triggered; combine with other reviewed exports in the
existing freeze_corpus workflow, which requires held-out quiz records for a
reviewed package. Tests use only synthetic archives and dummy source URLs.

Next adapter: NDT 2.0, https://www.nb.no/sprakbanken/ressurskatalog/oai-nb-no-sbr-86/
(two 2.9 MB archives with official train/dev/test splits). Preserve these splits
and the common document identity with NorNe; do not put official evaluation
documents into AHA train groups. No NDT importer or actual source download yet.

## 1.6 source priorities and licence correction
The first 30 work titles were matched against the provider's official text index (2023-01-19). `literature-first-tranche-1.6.json` records titles, provisional genres and proposed author grouping only. No archive file path or checksum has yet been verified. NDT's own licence https://www.nb.no/sbfil/trebank/license_ndt.txt releases linguistic annotations under CC0, excluding original third-party text; NorNe links the comparable 2014 licence https://www.nb.no/sbfil/dok/LICENSE_NDT.txt. Do not assume blanket permission to train on or export original texts. Raw archive acquisition attempt failed (network/DNS); no actual text intake. `annotation_profile.py` accepts explicitly reviewed normalized CoNLL-U files only, with official split labels and stable underlying document IDs. It is not a validated NDT archive parser. It produces aggregate counts of fixed UPOS/dependency labels, not original token forms, lemmas, sentence sequences or training records. Verify normalization and source document IDs independently. Separate rights review remains required for any text import.

## 1.7 public archive schema probe
The provider's catalogue https://www.nb.no/sprakbanken/ressurskatalog/oai-nb-no-sbr-81/ expressly identifies the 2023 Bokselskap dataset as public-domain or released by permission and CC0. The local DNS lookup and download still fail. For this single specifically public archive only, the development branch has a bounded GitHub Actions schema probe. It runs the existing parser and outputs aggregate counts, archive digest, byte size and duplicate-passage counts, with no source text, individual filenames, source IDs, passage hashes, raw artifact or model training. Temporary archive is removed after the run. No private/internal source data may enter this job. This is a narrow public readiness check, not a general exception to local-only reviewed imports or permission to train. The actual result remains pending until the run completes. All work-level approvals and exact local review remain required. The six annotation controls and earlier literature adapter tests passed in run 48903285413 (205 knowledge tests total).

## 1.8 actual archive receipt and schema remediation
Run 48945486346 downloaded 38,661,436 bytes with SHA-256 5bca77169226f9f2e9ca142cd10b7a8c39b922e43b3fd6739daba68eda00c7fb. All 382 XML members were blocked as generic ValueError by the first conservative parser; zero eligible passages. Root cause not yet established. The next run pins these exact bytes and records fixed schema categories (DTD, encoding, root, body layout, parse failure) without printing document text or paths. The parser can remove one strictly bounded external TEI DTD declaration in the prologue without fetching or resolving it. Internal subsets, entities, malformed declarations and unsupported XML remain blocked. Five new tests verify safe removal, rejection, and diagnostic privacy. The real archive run remains pending. No work approval or text export.

## 1.9 verified parser admission and unnamespaced TEI
Run 48945648305 verified the pinned archive, 382 XML members, 5 admitted documents, 7,920 candidate passages, 7,876 distinct passage hashes, 44 repeat passages, 1,187,780 characters and 962 excluded passages in admitted documents. 375 documents were rejected for unnamespaced TEI, one for unsupported DTD and one for body layout. The same parser now accepts a uniform namespace-free TEI body, normalizing only the in-memory tags. Mixed namespaces remain blocked; no external entities or DTD fetching. Added word counts (Unicode word spans, not tokenizer tokens), a bounded archive-wide 500,000 passage limit, and review queue v2 so old approvals cannot silently carry over after parser changes. Six additional tests. A new run on the pinned archive is required to measure actual coverage; no claim of 380 admitted works yet. No source text publication, approvals or model training.

## 2.0 verified authentic corpus and context profile
Run 48946016212 admitted 379/382 documents, 411,308 passages, 404,516 distinct exact hashes, 6,792 repetitions, 82,324,766 characters and 14,856,229 Unicode word spans. Three documents remain blocked (one DTD, two body layouts); 39,030 excluded passages in admitted documents. 232,156 candidates are shorter than 100 characters. No passage approved. The new aggregate context profile retains the exact v2 admission decisions, groups adjacent accepted paragraphs/verse lines within structural boundaries, avoids skipped passages and different documents, and uses a 4,096-character target (oversize singletons retained). It counts exact BPE tokens including BOS/EOS for independent passages and joined blocks, using the existing 512-vocabulary tokenizer fit ONLY on the frozen synthetic train split. A string-based ordered merge counter is tested against the reference encoder. Reports context-fit counts/words for 256 through 4096 tokens and full conservation, no raw text or identifiers. This measures capacity under one synthetic tokenizer, not final tokenizer suitability, rights approval or model learning. Six new tests. New probe pending.
