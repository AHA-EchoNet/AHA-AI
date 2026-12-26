# Skrivemotor 2.5 – privat Academy-inntak

Eksporter læringsbiblioteket fra Skrivemotorens lokale økt til en privat mappe utenfor Git. Ikke legg råtekster, tilbakemeldinger, eller læringsbibliotek i GitHub.

Fra AHA-AI:

    python knowledge/academy_writing_intake.py /privat/aha-skrivetrening-bibliotek.json --out /privat/skrivekandidater.json --confirm-local-review

Utdata inneholder bare hasher, metode-ID-er, kategorier, opphav og ventende kontrollstatus. Også metadata kan være sensitive; hold dem private. Den opprinnelige filen må bevares privat for gjennomgang; hasher binder nøyaktig fil og kandidat, men er ikke en attestasjon. Alle kandidater må vurderes av en uavhengig autorisert redaktør. Rettigheter til trening, redistribusjon og offentlig innhold avklares særskilt, personvern etterprøves og korpusgrupper/holdout tildeles separat. Denne køen er ikke et godkjent korpus og kan ikke sendes rett til eksisterende treningspreflight. Ingen trening eller kanonisk skriving.

Test: cd knowledge && python -m unittest test_academy_writing_intake -v

Kildeformat: EchoNetAHA/AHA-EchoNet PR #1676, aha.skrivetrening.library.v1. Ingen autentiske tekster inkludert.
