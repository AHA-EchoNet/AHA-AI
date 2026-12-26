# Skrivemotor 3.7 — parvis sammenlikning med likt tokenbudsjett

Status: lokalt gjennomført syntetisk forsøk, ingen produksjonsgodkjenning.

## Hvorfor forsøket er nødvendig

3.6 bestod samtlige 17 GitHub-workflows på f59d7dde88c7d0206a1b35e08c13f5dae344fbe7, inklusive 421 Micro-tester og full språk-warmup. Men den brede armen fikk 23 848 superviserte warmup-tokens mot 14 580 i kontrollen selv om begge fikk 80 oppdateringer. 3.6 viste dessuten 0/16 bevart anker og svært dårlig faktisk tekst. Grønne tester er ikke språkkompetanse.

## Metode

Bruk eksisterende frosne syntetiske data, fem språkfamilier (199 utvalgte poster), 64 revisjonseksempler, felles tokeniserer (512), identiske tilfeldige startvekter per par, samme Micro-arkitektur, AdamW-konfigurasjon og 80 + 160 oppdateringer. Før warmup trekkes fire vinduer med tilbakelegging per oppdatering og arm; parene beskjæres til den korteste lengden med deterministiske, kontinuerlige utsnitt fra de opprinnelige vinduene. Ingen sammenføyning av poster eller innsetting av kunstige EOS. Lik vektor av fire lengder i hver oppdatering sikrer likt faktisk tokenbudsjett og lik paddet batch-form. Samme revisjonssekvens og reset av optimizer på begge. Utvalg er vindu-uniformt, ikke balansert på semantisk vanskelighetsgrad; beskjæring endrer kontekst og eksponering. Dette er ikke en isolering av all forskjell i innhold eller FLOP-måling.

Brukte 42, 43, 44 uten modellvalg etter resultat. Python 3.12, torch 2.6.0 CPU. Begge de historiske evalueringssettene (8 utviklingsoppgaver kalt fresh i kodeformatet og 16 tidligere undersøkte oppgaver) er gjenbrukt: resultatene er utviklingsdiagnostikk, ikke en blind eller uavhengig test. Ingen autentiske treningsdata er brukt.

Kjør eksisterende 3.6 uendret ved å utelate flagget. For 3.7:

    python experiments/micro-1.0/writing_language_warmup.py --allow-demo --match-warmup-tokens --seed 42 --out /tmp/warmup37-42

Gjenta med 43 og 44 i nye kataloger. Ikke velg beste frø etter gjenbrukt utviklingssett.

## Resultat

| Frø | Warmup-tokens per arm | Revisjonstokens per arm | Revisjon: utviklings-perpleksitet | Bred: utviklings-perpleksitet | Anker (rev/bred) |
|---:|---:|---:|---:|---:|---:|
| 42 | 12186 | 29452 | 71.93 | 87.87 | 0/8 · 0/8 |
| 43 | 12473 | 29273 | 69.31 | 75.78 | 0/8 · 0/8 |
| 44 | 12421 | 30247 | 67.92 | 80.75 | 0/8 · 0/8 |

Den smale revisjonsarmen hadde lavere perpleksitet på begge gjenbrukte sett i alle tre par. Ingen av de 48 genererte tekstene på utviklingssettet bevarte målets anker. Alle 48 var gyldig UTF-8, men flere hadde lange repetisjoner og de gjennomleste eksemplene var synlig usammenhengende. Uavhengig menneskelig vurdering er ikke gjennomført. Dette viser at korrekt tokenisering og lavere tap ikke er tilstrekkelig for redaksjonell evne. Ingen bred warmup-forbedring dokumentert; heller ingen generell negativ konklusjon om språkdata fra et så lite syntetisk forsøk.

## Kontroller og neste port

- 26 lokalt kjørte skrivetester (fem nye), bestått.
- Eksakt lik 3.6-rapport på arkivert ettstegs kontroll; begge sluttdigester og alle utdata identiske.
- Alle seks 3.7-kontrollpunkter lastet tilbake og vektdigester kontrollert.
- Neste steg: frys et nytt, uavhengig redaksjonelt prøvesett før nytt treningsvalg. Dokumenter dataopphav og bruksrett; gjenbruk #5 sin eksisterende korpus- og overlappsrevisjon fremfor parallell import. Evaluer kildetrohet, bevart mening, anker, språkflyt og usikkerhet med eksplisitt menneskelig rubrikk. Ingen produksjon før slik separat godkjenning.

Artefaktpakken inneholder fullstendige rapporter, seks forsøksvekter og SHA-256, lokalt testbevis. Ikke legg vektene i Git; kun metode, test og resultatrapport hører til i Git.
