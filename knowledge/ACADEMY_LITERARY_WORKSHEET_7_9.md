# Academy 7.9 — individual literary evidence worksheet

The first source track is the pinned Bokselskap 2023 archive. The National
Library catalogue (https://www.nb.no/sprakbanken/ressurskatalog/oai-nb-no-sbr-81/)
lists approximately 380 works and CC0. This is catalogue evidence, not a
separate assessment of every edition or editorial addition.

With all three original archives present, prepare a new private worksheet:

```sh
python knowledge/academy_literary_worksheet.py ARKIV --private-worksheet PRIVAT/litteratur-gjennomgang.json
```

The worksheet uses the existing mixed pilot inventory and literary priority
selection. Each selected passage is replayed against the exact XML member,
ordinal, text and digest, author-derived group, original split and language
hint. The work section includes header titles, bibliographic title and date
text, availability text, and any matching publisher crosswalk entry. These
are limited metadata excerpts, not a full bibliography or licence
determination. Missing dates can reflect absent textual date content rather
than missing date attributes. Reserve works without a publisher match
remain in the queue and require manual identity review. All individual
checks and decisions start pending. No new text is admitted to the pilot.

Review the exact edition and body passage, including whether its historical
language belongs in the intended Bokmal pilot; inspect rights and privacy
evidence separately. Record actual decisions in the existing individual
review file and rights register, not by editing the worksheet and treating
it as authorization. The worksheet is a source evidence aid, not an export
format, and has no automatic import of approvals. Do not commit it.

The public CI probe downloads only the pinned literature archive, uses the
standalone literary priority inventory, and prints aggregate counts only.
Its candidate set is not the exact mixed-source inventory because mixed
collection deduplicates across sources. The CI counts therefore do not
authorize or certify the 48 mixed-source literary candidates. Both modes
perform source replay, and neither trains a model or grants rights.
