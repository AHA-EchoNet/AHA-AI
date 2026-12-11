# AHA Training Academy 1.0

Separate three objectives: broad language pretraining, AHA knowledge specialization, and reasoning instruction. Micro remains a small experimental baseline; the completed transfer trial 48891225393 produced 0/16 structurally valid reflections. More template variants are not a substitute for well-authored examples.

## Source-grounded authoring

Use the existing approved/frozen corpus, not the 102-file metadata plan directly. The local authoring queue creates six distinct briefs per eligible train-source record: explanation, mechanism, counterexample, alternative explanation, source critique and productive question. These are blank briefs, not completed examples. It does not read validation/test data, call a model or assert that an author has reviewed a source. Keep authoring files outside Git and public CI.

```sh
python knowledge/training_academy.py prepare /local-private/reviewed-corpus --limit 100 --out /local-private/academy-briefs.json
python knowledge/training_academy.py export /local-private/reviewed-corpus --bundle /local-private/reviewed-briefs.json --out /local-private/academy-derived.jsonl
```

An authorized author writes the question, answer, explanation and exact supporting quotes. A different authorized reviewer checks evidence, nontriviality, uncertainty, language, rights and all three approval flags. The software validates identifiers, exact source hashes, exact quotes and review fields; it cannot certify reviewer identity or semantic quality. Export retains the train group and canonical facts. The derivative JSONL is not a standalone frozen corpus: use the original authorized raw exports plus the reviewed derivatives in the existing freeze workflow. Do not replace or expand evaluation groups. Independently authored evaluation examples must be maintained separately. No model activation.

## External foundation

The NCC public documentation reports about 30 GB and different licenses by doc_type. The candidate registry records reported licenses, not permission. Prioritize reviewing CC0 and NLOD subsets, exclude noncommercial categories unless expressly resolved, and separately assess share-alike and underlying content rights. Resolve documentation inconsistencies, pin a dataset revision and exact manifest, review personal information and withdrawal history, and measure OCR quality, language balance, duplicates and actual token counts before download/training. No external data is downloaded by this project. See https://huggingface.co/datasets/NbAiLab/NCC/blob/main/README.md and https://data.norge.no/guide/veileder-apne-data.

Targets (not achieved counts): 10,000 independently checked derived examples for a pilot, then 100,000 and 1,000,000 if quality and source coverage justify scaling. Evaluate sample quality and diversity before increasing volume. Keep a separate evaluation group with genuinely new domains and independent authors, not random variations of training tasks. Real rights and compute approval remain prerequisites.

## Completed synthetic authoring pilot (1.1)
48 development-authored draft examples across eight existing synthetic train passages (film, acoustics, history, food, reading, workshop organization, urban studies and narrative). All six skills per passage. Actual questions, answers, explanations and exact source quotes; possible mechanisms and counterexamples marked as hypotheses where appropriate. No independent reviewer, no review flags, no permission to train or publish the derivatives. `python knowledge/academy_pilot.py --allow-demo --out /local-private/academy-pilot.json` attaches these drafts to the existing authoring briefs and checks source identity and split. Five new tests check coverage, quote binding, approval rejection, split isolation and metadata-only catalogue. This is a dry run of authoring, not a training run; reused synthetic train passages cannot be independent evaluations.

Four additional candidate resources from Språkbanken: NDT 2.0, NorNe, Norsk ordbank and bokselskap.no 2023. Their source pages report licenses, not our authorization. NDT and NorNe share underlying text; do not treat them as independent training/test sources. No archive downloaded or rights approved. The older NCC documentation contains an explicit restriction on use outside the National Library; resolve the applicable terms before any NCC intake. No automatic import.

## Complete first synthetic production set (1.2)
The pilot now contains all sixteen previously designated training passages, six distinct authored examples each (96 total), with exact source quotes, answers and explanations. Eight validation/test passages remain outside authoring. Added cartography, work allocation, music, soil science, language semantics, museum communication, writing pedagogy and transport evaluation. The read-only `academy_draft_quality.py --allow-demo --out /local-private/triage.json` checks trigram similarity between answers/questions, high source-phrase overlap and missing counterexample uncertainty markers. Flags prioritize review, never certify correctness or reject a legitimately shared formulation by themselves. All 96 require independent review; no real source import, training approval or weight update. Five additional unit tests exercise triage. The original 48 are preserved, and no validation/test passages are turned into training questions.

## Expanded domain curriculum (1.3)
Added twelve original fictional source texts, with 72 completed development-authored drafts: logic, statistics, ecology, ethics, economics, democracy, technology, psychology, geography, physics, normative interpretation and journalism. The 96 original drafts remain unchanged. `python knowledge/academy_expansion.py --allow-demo --out /local-private/academy-expanded.json` builds a separate demo corpus via the existing freeze and authoring pipeline and runs read-only quality triage on all 168 drafts. The original eight held-out passages are not selected for authoring. Four tests cover source groups, preservation, quotation binding and triage. No external or private source text imported; no independently reviewed examples and no weight updates. This is a broader reasoning curriculum, still synthetic and limited in diversity; genuine reviewed corpus expansion remains essential.

## Authentic literature intake (1.4)
Added a local, bounded TEI P5 adapter and work-level review queue for the bokselskap.no 2023 corpus. Eight synthetic-fixture tests cover provenance, exclusions, archive safety, author grouping and explicit approvals. No actual archive downloaded or validated; document schema coverage remains unverified. Read [LITERATURE_INTAKE.md](LITERATURE_INTAKE.md) for the workflow. Prior Academy run 48895696710 passed all 189 knowledge tests.
