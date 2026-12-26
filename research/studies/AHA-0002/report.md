# AHA-0002 – Geografisk dekning av HistoryGos Oslo-katalog

**Versjon 0.1, 18.12.2026. Eksplorativ, ikke fagfellevurdert.** Dette er første delanalyse av protokollen, ikke en avsluttet studie av Oslos kulturminnebestand. Avstandsanalysen og den utvidede stifiltreringen er eksplorative metodevalg, ikke forhåndsregistrerte hypoteser.

## Datagrunnlag og metode

HistoryGo-commit: `77ec59e222b050d3976a3c42b85558043430c071`. Se [kildemanifest](sources.json) for låste Git-blob-ID-er og de 14 ekskluderte kildefilene. Hele manifestet og genererte stedsindeksen ble lest som JSON. Standardutvalget inkluderer paths `places/<kategori>/oslo/`; utvidet utvalg inkluderer dessuten særskilte Oslo-kataloger under `places/sport/europa/norway/`. Enhet: unik ID i den genererte indeksen, ikke fysisk objekt. Andre Oslo-steder uten slik path kan mangle (f.eks. en historisk Oslo-post i `places/historie/norge/`). Ingen geokoding mot bydels- eller kommunegrenser er utført.

Avstand måles fra indeksens egen Oslo S-markør med haversineformelen (jordradius 6371,0088 km), ikke gangavstand. Intervaller er [0,1), [1,3), [3,5), [5,∞) km. Gjenta med de tre statusene `verified`, `verified_geometry`, `verified_historical_source`. Dette viser registrert kildestatus, ikke uavhengig geografisk verifikasjon.

## Resultater

- Hele katalogen: 1 552 manifeststier, 1 538 indeksposter. Alle de 14 manifeststiene uten indekspost ble slått opp i kildefil og kontrollert mot eksklusjonsregisteret; samtlige var eksplisitt deaktivert. Ingen uregistrerte indeksstier eller duplikate manifest-/indeksstier, og ingen indeksposter med deaktivert ID. Dette er sti-/eksklusjonsavstemming, ikke full innholdsparitet.
- Strengt Oslo-utvalg: 565 poster. Utvidet: 592 (27 idrettskatalogposter ekstra), 592 unike ID-er og 592 numerisk gyldige koordinatpar.
- 581/592 (98,1 %) har en av de tre verifiserte statusene. De resterende 11: 4 candidate, 4 needs_source, 3 needs_manual_visual_qa.

| Avstand fra Oslo S | Utvidet utvalg | Kun verifisert status | Strengt utvalg |
|---|---:|---:|---:|
| Under 1 km | 176 | 176 | 175 |
| 1 til under 3 km | 228 | 227 | 216 |
| 3 til under 5 km | 99 | 93 | 92 |
| 5 km eller mer | 89 | 85 | 82 |
| Totalt | 592 | 581 | 565 |

404/592 = 68,2 % innenfor 3 km; strengt utvalg 391/565 = 69,2 %; kun verifisert status i utvidet utvalg 403/581 = 69,4 %. Resultatet er forholdsvis stabilt mellom disse tre avgrensningene.

### Kategorier (runtime-indeksens kategori, ikke stiens kategori)

| Kategori | Antall |
|---|---:|
| historie | 98 |
| by | 97 |
| natur | 80 |
| naeringsliv | 55 |
| kunst | 42 |
| litteratur | 42 |
| sport | 31 |
| vitenskap | 29 |
| politikk | 25 |
| scenekunst | 25 |
| subkultur | 24 |
| religion | 17 |
| musikk | 10 |
| media | 7 |
| film_tv | 3 |
| helse | 3 |
| psykologi | 3 |
| utdanning | 1 |

Særlig sport er følsomt for katalogstruktur: 4 i strengt utvalg, 31 i utvidet. Kategoriendringer og kildehierarki må derfor dokumenteres ved senere sammenligninger.

## Fortolkning

Det undersøkte apputvalget er sentrumsorientert målt mot Oslo S. Dette kan gjenspeile redaksjonelle prioriteringer, turistattraksjoner, tilgjengelig dokumentasjon, flere kort per område eller faktisk romlig variasjon; dataene avgjør ikke hvilken forklaring som er riktig. Veier, ruter og områder har representative ankerpunkter, ikke full geografisk utstrekning. Det er ikke grunnlag for å si at bestemte bydeler mangler kulturminner, eller at appen er representativ for kommunen. Det er heller ikke tidsserie.

## Etterprøvbarhet

Se [resultater](results.json), [kilder](sources.json) og [analyseprogram](analyze.mjs). Kjør fra AHA-AI: `node research/studies/AHA-0002/analyze.mjs /sti/til/låst/History-Go research/studies/AHA-0002/sources.json`. Programmet krever eksakte Git-blob-ID-er og stopper ved uavklarte sti-/ID-avvik.

Videre: skaff daterte bydelsgrenser, lag en robust geografisk join med definert håndtering av grensepunkter, sammenlign med eksternt kulturminneregister og vurder enheter/utvalgsbias. Ingen redaksjonell publisering er godkjent.
