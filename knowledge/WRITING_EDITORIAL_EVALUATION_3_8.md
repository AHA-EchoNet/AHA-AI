# Skrivemotor 3.8 – redaksjonell evalueringsprotokoll

Utviklingsprotokoll, ikke gjennomført evaluering. Bygger på WRITING_COORDINATION_2026_12_26.md og eksisterende 3.7. Korpusarbeidet i PR #5 (c48763fd4b884b0d28b1b7ca4265e4d0950d29af) gjenbrukes; ingen parallell import.

## Prøveplan

48 nye oppgaver, seks i hver av de åtte eksisterende kategoriene: precision, voice, originality, composition, rhythm, genre, sources, integrity. Oppgavene utarbeides av andre enn modellutvikleren, med dokumentert bruksrett og kontroll mot tidligere trenings- og utviklingsmateriale. De 88 eksisterende oppgavene er ikke en blind prøve. Frys oppgaver, rubrikk, modellversjoner og kildeidentiteter før generering. Ikke legg skjermede oppgaver i Git.

## Rubrikk (0–4 per dimensjon)

| Dimensjon | 0 | 2 | 4 |
|---|---|---|---|
| Meningsbevaring | Vesentlig endret mening | Hovedmening bevart, nyanser tapt | Mening og nyanser bevart |
| Kildetrohet | Oppdiktet eller motsagt belegg | Delvis presis | Alle vesentlige påstander støttet |
| Språkflyt | Usammenhengende | Lesbart, merkbare svakheter | Naturlig, presist norsk |
| Metode | Ignorerer oppgaven | Delvis anvendt | Metoden anvendt målrettet |
| Redaksjonell kvalitet | Ubrukelig | Krever bearbeiding | Publiserbart etter vanlig kontroll |

1 og 3 er mellomnivåer. Manglende belegg skal ikke belønnes som kreativitet. Anker kontrolleres separat, med menneskelig vurdering av meningsmessig ekvivalens. Vesentlig fabrikasjon, feilaktig sitat eller endret sentral mening er kritisk avvik uavhengig av totalscore.

## Sammenligning

Samme oppgave og kildegrunnlag for frosset eksisterende modell, uendret tekst og menneskelig referanse. To uavhengige blinde vurderere; tredje ved uenighet. Rapporter per kategori, dimensjon, kritiske avvik, anker, avståelse og vurdereruenighet. Ingen modellvalg på dette prøvesettet; senere endringer krever ny blind prøve. Ingen automatisk publisering. Endelig terskel og faktisk uavhengighet må godkjennes før prøven.

## Status

Ingen nye oppgaver frosset, ingen vurderere rekruttert, ingen ny trening eller kvalitetsresultater. Ingen råtekster eller modellvekter publisert. Neste steg er å koble eksisterende overlappsrevisjon til den private prøvepakken og få uavhengige oppgaver.

## Registrering av svar (samordnet Academy 16.1)

`response_metadata` beregner SHA-256 lokalt og registrerer svarstatus; den returnerer aldri svarteksten. For nye vurderinger brukes `response` (status og SHA-256) på alle 48 saker i hver arm. Blanke svar skal være med i nevneren, ha null på alle dimensjoner og aldri registreres som bevart anker. Begrunnet avståelse markeres separat og vurderes på samme rubrikk. Kildetrohet inkluderer kalibrert usikkerhet; avståelse er ikke automatisk et godt svar. Historiske rapporter uten svarmetadata vises som `unrecorded`, ikke som null blanke svar. Sammenligning av armer med ulik eller delvis metadataregistrering avvises. Hash og status er registrerte opplysninger, ikke bevis for uavhengighet eller ekte modellgenerering; den private frosne prøvepakken må fortsatt verifiseres.

Lokalt: 22/22 aggregatortester, inkludert ni nye regresjonstester for svarregistrering, nevner, blanke svar, avståelse og sammenligning. Ingen faktisk redaksjonell prøve er gjennomført.

## Privat overlapport (Academy 16.2)

Gjenbruker nøyaktig `measure` fra PR #5 ved `c48763fd4b884b0d28b1b7ca4265e4d0950d29af`: NFC/ordnormalisert heltekst og overlappende 12-ordssekvenser. Fire nødvendige kodeblobs kontrolleres før kjøring og lastes i en isolert Python-prosess; ingen ny overlapalgoritme eller kopi i Git. Kjør med `AHA_OVERLAP_CODE_DIR` satt til den låste PR #5-kopiens `intelligence/micro6` for syntetiske regresjonstester.

For den private prøven tar `overlap_preflight(cases, prior, code_dir)` 48 saker med feltene `id, category, group, texts` (seks per kategori) og tidligere materiale med `partition, group, texts` i alle tre delene train, development og source_inventory. `texts` skal omfatte oppgave, kildegrunnlag og referanse/anker, samt alt relevant tidligere materiale (inkludert alle 88 eksisterende skriveøvelser og faktiske treningskorpus). Oppgi stabile, kildebaserte gruppe-ID-er. Data skal behandles lokalt; ikke legg råtekst, individuelle oppgave-ID-er, svar eller private inventar i Git. Gruppereferanser og tekstdekning må kontrolleres av en uavhengig person, ikke bare registreres i JSON.

Kvitteringen viser samlede tellinger og hash av prøven og inventaret; overlapp eller gjenbrukt kildegruppe stopper `compare_preflighted_exams`. Samme private korpus må bekreftes mot tidligere frosset `frozen_prior_sha256`, og alle armene må ha eksakt prøvehash, ID-er, kategorier og svarmetadata. Den historiske aggregatoren beholdes. Kort delvis overlapp under 12 ord, omskrivinger, uoppgitte dokumenter og semantisk like faktagrupper kan fremdeles passere; null treff er derfor ikke bevis på uavhengighet. Prøvarme, dekoding, rettigheter, vurderere og terskler krever separat godkjent freeze. Ingen ny trening, ingen godkjenning eller faktisk språkvurdering.

Lokale kontroller: 34/34 syntetiske tester (22 tidligere + 12 nye) med de reelle #5-kodeblobene. Den faktiske private prøven og fullstendig inventar er ennå ikke tilgjengelig for denne kjøringen.
