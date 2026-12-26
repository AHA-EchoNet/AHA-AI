# Academy 15.6 – ord i kontekst

Forsøksvarianten bruker modellen fra 15.5 uten ny trening. Kilder og modellbeskrivelse finnes i ACADEMY_LM_15_5.md og academy-155.json. Den valgfrie parameteren context i 15.5 gjør at tidligere resultater kan gjenskapes med og uten de nye reglene.

Ord på minst fire bokstaver som slutter på «er» og opprinnelig har merket X, N eller V, kan tolkes som substantiv etter bestemmer eller eiendomsord og som verb etter personlig pronomen. Også enkelte omvendte setninger støttes. Rangeringen gir trekk for utvalgte mønstre med gjentatte verb, manglende subjekt og ufullstendige avslutninger. Dette er forenklede regler. De kan ramme korrekte setninger og overse feil.

## Kontroller

På 12 ordformer i to håndlagde eksempler hver traff de faste klassene i 7 av 24 tilfeller og kontekstreglene i 20. Ukjent teller som bom. 15.6 bommet på «ringer» som substantiv, «tegner» i begge roller og «handler» som substantiv. Prøven er tilpasset problemet og gir ingen generell presisjonsmåling.

| Samme 300 utviklingsforsøk som i 15.5 | 15.5 | 15.6 |
|---|---:|---:|
| Tema i begge setninger | 237 | 230 |
| Blanding av temaer | 87 | 82 |
| Ordforbindelse mellom setningene | 294 | 290 |
| Avsnitt med regelutslag fra 15.3 | 24 | 24 |

Tematreff i første setning falt fra 256 til 246. Lavere temablanding kan delvis skyldes tap av temaet. Ingen generell forbedring i fritekst er dokumentert. 15.5 er fortsatt standard i draft. 15.6 brukes eksplisitt via generate eller analyze.

## Kjøring

Fra experiments/insight-bridge med Node.js 22 eller nyere. Ingen eksterne råtekster kreves for disse kontrollene.

```sh
node academy-lm-156.cjs "stedet" "jernbanen stasjonen tog"
node --test academy-lm-156.test.cjs
AUDIT_156=1 node --test academy-lm-156.test.cjs
node -e 'console.log(require("./academy-context-156.cjs").check(require("./academy-lm-152.cjs").open(require("./academy-lm-151.cjs").open())))'
```
