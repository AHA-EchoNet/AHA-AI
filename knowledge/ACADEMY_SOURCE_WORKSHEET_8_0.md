# Academy 8.0 — municipal and speech source review

The literary standalone probe in Academy 7.9 replayed 48 passages from
12 works, all with missing language hints and yellow risk. This is
technical source fidelity, not authorization or a verified Bokmal set.

Prepare the two remaining source worksheets locally, with the original
three pinned archives present and a private destination outside Git:

```sh
python knowledge/academy_source_worksheet.py ARKIV municipal --private-worksheet PRIVAT/municipal-review.json
python knowledge/academy_source_worksheet.py ARKIV speech --private-worksheet PRIVAT/speech-review.json
```

The municipal path selects existing priority candidates, then replays each
document and page ordinal, exact text and digest, original language label
and document-derived split against the pinned municipal archive.
It applies the existing risk and sensitive-case/OCR warning filters.
The page text is extracted OCR, not a verified transcription of the
original scanned document. Review OCR against the actual source image
where available, and inspect privacy, rights and language individually.

The speech path validates all original speech inventory records against
the pinned metadata, checks speaker/recording split isolation, then
replays the selected subset. The worksheet includes private metadata
speaker/recording identifiers, not verified real identities. No audio
is listened to, no speech recognition is evaluated, and no participant
consent is established. This is a written transcript pilot only.

All worksheet decisions and checks remain pending. They are evidence
aids, not export or approval formats. Record actual human decisions in
the existing individual review, rights registry and independent holdout
review. Keep worksheets and identifiers outside Git. Public CI jobs use
standalone priority estimates, not the exact mixed-source inventory;
only aggregate counts are emitted. No corpus or model is produced.
The separate full-archive replay jobs can fail on network or resource
limits and must not be treated as passed until their logs confirm success.
