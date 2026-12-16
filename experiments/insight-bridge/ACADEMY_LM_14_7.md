# Academy 14.7 – lengre tegnkontekst

Kjør i experiments/insight-bridge med Node 22 eller nyere. Generering bruker kun vektene i Git. Trening og full evaluering krever HISTORY_GO_ROOT satt til lokal History-Go-kopi med filversjonene fra begge manifestene.

```sh
node academy-lm-147.cjs Oslo
node academy-lm-147.cjs > /tmp/academy-147.json
node --test academy-*test.cjs
```

De 40 tidligere stedene er utvidet med 300 fra posisjon 60–359 i Paradispartiet/History-Go sitt stedsmanifest, med hver tiende fra 60 holdt utenfor. Bare stier, Git-blob-ID og deling er lagret for de nye stedene. 302 treningssteder og tre korte AHA-linjer gir 62759 prediksjoner per epoke. Nettverket er trent fra bunnen med frø 147 i åtte epoker. 12 tegn, 24 skjulte enheter og 14040 vekter kodet som little-endian int16 med skala 8192 i base64. Ingen endring i hovedmodell eller chat.

Begge modeller starter målingen ved tegn 13 i hvert dokument. Lavere bit per tegn er bedre.

| Teststeder | Tegn | 14.6 treff | 14.7 treff | Bit før | Bit etter |
|---|---:|---:|---:|---:|---:|
| 8 tidligere | 2935 | 1061 | 1097 | 3,2481 | 3,1559 |
| 30 nye | 5614 | 1687 | 2377 | 3,5966 | 2,9260 |

Ved 10000 genererte tegn per modell med samme starttekst og tilfeldighetsfrø fant vi 114 av 1144 ord i 14.6 og 120 av 1074 i 14.7 i det utvidede treningsordforrådet. Målet teller bokstavsekvenser på minst tre tegn. Det måler hverken grammatikk eller fakta. Stedene kan dele formuleringer. Både datamengde, arkitektur og trening er endret, så effekten av kontekst alene er ukjent.
