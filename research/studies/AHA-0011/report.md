# Samme tall, ulike taktiske systemer

**AHA Research · AHA-0011 · FootballManager · v0.1 · 30. desember 2026**

En eksplorativ, deterministisk studie av formasjonsmotoren. Dette er **ikke** en studie av virkelige kampresultater.

## Resultat

Den eksisterende kunnskapsmotoren skiller mellom 46 kuraterte systemer fordelt på 24 grunnformer. Vi kjørte motoren for alle 2 070 retningsbestemte kombinasjoner av to forskjellige systemer (1 035 uordnede par). Selvsammenligninger er utelatt.

| Modellklassifisering | Antall | Andel |
|---|---:|---:|
| Gunstig | 288 | 13,9 % |
| Balansert | 1494 | 72,2 % |
| Risikabel | 288 | 13,9 % |

27 av 46 systemer hadde både gunstige og risikable klassifiseringer mot forskjellige motstandere. 16 systemer hadde ingen gunstig klassifisering ved terskelen ±2. Dette er egenskaper ved modellen, ikke et mål på systemenes kvalitet i fotballhistorien.

## Samme grunnform betyr ikke samme modellutfall

| Sammenligning av systemer med identisk grunnform | Antall av 47 par |
|---|---:|
| Ulik parameterprofil | 46 |
| Ulik score mot minst ett felles tredje system | 45 |
| Ulik klassifisering mot minst ett felles tredje system | 44 |

For eksempel har WM og WM Counter grunnformen 3-2-2-3. Sammenlignet mot de 44 øvrige systemene får de ulik modellklassifisering mot 13. Det viser at modellen ikke bruker tallformen alene.

## Følsomhet for terskel

| Minste absolutt score for gunstig/risikabel | Gunstig | Balansert | Risikabel |
|---:|---:|---:|---:|
| 1 | 724 | 622 | 724 |
| 2 (motorens standard) | 288 | 1494 | 288 |
| 3 | 81 | 1908 | 81 |

Klassifiseringen er svært terskelfølsom. Likheten mellom antall gunstige og risikable er en matematisk konsekvens av at parene analyseres i begge retninger og at modellen har antisymmetrisk score. Resultatene er derfor ikke uavhengige observasjoner.

## Etterprøvbarhet

Frossen [kildemanifest](sources.json), [analyseprogram](analyze.mjs) og [resultatdata](results.json). Programmet kontrollerer SHA-1 for Git-blobber, og gjennomførte 6 210 strukturelle parvise kontroller og 1 035 reverseringskontroller uten feil i tillegg til validering av dataprofilene. Ny kjøring ga byte-identisk resultat. Kjøring krever Node 24 og en checkout av kildefilene ved angitt commit.

## Hva vet vi ikke?

De samme redaksjonelt kuraterte styrkene og svakhetene som inngår i modellens definisjon brukes også i beregningen. Dette er ikke en uavhengig validering av fotballfaglige antakelser. Virkelige kampresultater, trenerbeslutninger, spillerkvalitet og kontekst inngår ikke. Vi kan derfor ikke slutte at et system vinner oftere, eller anslå vinnersannsynlighet. Neste steg er en uavhengig vurdering av profilene og separat empirisk kampstudie (AHA-0004).
