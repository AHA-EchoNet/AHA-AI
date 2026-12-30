# AHA-0005 v0.2 – Utdanning, jobbtilgang og økonomisk mobilitet

30. desember 2026 · Eksplorativ syntetisk simulering · Ikke fagfellevurdert

## Spørsmål
Hvordan påvirker utdanningskapasitet og antall arbeidsplasser betalingsrestanser over tre månedssykluser?

## Design
Fire deterministiske 90-dagers kjøringer med 12 fiktive personer, identisk startøkonomi, interesse og maksimal modellaptitude. Alle starter uten jobb og sertifikat. Motoren håndterer studie, modellprøve, kvalifikasjon, søknad, ansettelse, lønn og regninger. Daglig støttetak 20 kr, startbeholdning 100 kr, reserve 700 kr, månedlige regninger 9 400 kr. Lønn 180 kr/t, én time per ukedag. Gratis 60-minutters kurs med konstruert fire-spørsmålsprøve; ingen virkelige utdanningsdata. Seks jobber fra dag 0, enten beholdt eller utvidet til 12 på dag 30. Daglig studiekapasitet enten 6 eller 12. Ingen mat-/hvileaktiviteter i hovedscenarioene; dette er bevisst avgrenset regnskaps- og mekanismeforsøk, ikke realistisk levekårsmodell. Ekstra syvdagers diagnostikk inkluderer gratis mat- og hvileaktiviteter med modellert lindring 100.

## Resultater ved dag 90

| Studieplasser per dag | Stillinger fra dag 30 | Kvalifiserte | I arbeid | Lønn utbetalt, totalt | Restanser, totalt |
|---:|---:|---:|---:|---:|---:|
| 6 | 6 | 6 | 6 | 63 720 kr | 277 560 kr |
| 6 | 12 | 6 | 6 | 63 720 kr | 277 560 kr |
| 12 | 6 | 12 | 6 | 63 720 kr | 277 560 kr |
| 12 | 12 | 12 | 12 | 104 760 kr | 236 520 kr |

I det kombinerte scenarioet var restansene 41 040 kr lavere (14,8 %) enn referansescenarioet. Alle hadde restanser, og kontant-Gini var null i alle scenarioene ved dag 90; støtten var totalt 4 320 kr i hver hovedkjøring. Gruppen som kom i jobb fra dag 30 hadde fremdeles 21 360 kr ubetalt per person, mot 18 060 kr for gruppen som begynte tidligere. Dette er en modellert forskjell i tidspunkt for jobbtilgang, ikke et estimat på sosial mobilitet mellom generasjoner.

I de tre første variantene var restansene henholdsvis 95 160, 186 360 og 277 560 kr på dag 30, 60 og 90. I den kombinerte varianten var de 95 160, 166 920 og 236 520 kr. Dag 30-snapshot viser ny kapasitet før ansettelsesbeslutningen på samme dag; dag 31 viser 12 ansatte i kombinasjonen.

## Viktig sensitivitet
Uten mat-/hvileaktiviteter nådde behovsscorene 100. Motorens studieregel stanser studie ved sult eller tretthet >=95. Seks studieplasser den første dagen førte derfor til at kun seks ble kvalifisert i hovedforsøket. En ekstra syvdagers kjøring med samme seks plasser, men gratis måltids- og hvileaktiviteter, kvalifiserte alle 12 innen dag 2. Dette viser at den tilsynelatende vedvarende utdanningsflaskehalsen er avhengig av behovsmodell og testmiljø, ikke at seks daglige plasser generelt er utilstrekkelig. Gratis aktiviteter er en diagnostisk konstruksjon, ikke en finansiert tjeneste eller ernæringsanbefaling. Den diagnostiske kjøringen er for kort til å sammenligne restanser ved dag 90. Motoren tillot fortsatt arbeid i hovedforsøket ved maksimal behovsscore; dette begrenser realismen.

## Etterprøvbarhet
Låst [kildemanifest](../sources.json), History-Go kandidatcommit c4a8978f6d7572e0d33802baea3ffdfddd8249a3, [PR #7985](https://github.com/Paradispartiet/History-Go/pull/7985). Samme kilde som v0.1. Kjør med Node.js:
```sh
node analyze.mjs /sti/til/pinned/History-Go > full.json
node compact.mjs full.json > results.json
```
To fullstendige kjøringer ga byteidentisk rå JSON og komprimert resultat. 4 × 91 + 8 = 372 snapshots, 4 464 konto-snapshot-avstemminger uten feil. Kapasitetsgrense og krav om kvalifikasjon for ansatte ble kontrollert i alle snapshots. [Resultater](results.json) er kompakt lagret med eksplisitte kolonnenavn, daglige aggregater og individuelle sjekkpunkter; beløp i øre.

## Begrensninger
Lønnsprofil, aktøridentiteter, spørsmål og kapasitet er konstruert. Lik aptitude og modellens deterministiske rangering kan favorisere bestemte ID-er; ingen tilfeldig trekning eller representative data. Ingen realistisk konsum, skatter, offentlig finansiering, arbeidsgiverkostnader eller generell arbeidsmarkedsmodell. Fortsett med finansierte behovsaktiviteter over hele 90-dagers horisonten, variasjon i jobb- og studieprofiler, lengre arbeidsdager og uavhengig validering. Ingen endring av Civication-produksjon, ingen redaksjonell publisering.
