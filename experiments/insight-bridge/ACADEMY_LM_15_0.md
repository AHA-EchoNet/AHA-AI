# Academy 15.0 – generering med hele ord

Forsøket er adskilt fra chat og tidligere modeller. Det bruker 1 076 treningssteder, 58 fagavsnitt og tre korte linjer fra den fryste delingen i 14.8. Ingen råtekster er inkludert i tillegget. Ordlisten og frekvensene kan røpe ord og korte fragmenter fra grunnlaget.

## Prøv modellen lokalt

Kjør i experiments/insight-bridge med Node.js 22 eller nyere. Første argument kan være handel, jernbane, kultur eller historie. Andre starttekster gir fri generering. Siste argument er et tilfeldig frø.

```sh
node academy-lm-150.cjs jernbane 150
node academy-lm-150.cjs "ved elva" 151
node --test academy-lm-150.test.cjs
```

Den statistiske modellen teller ord etter inntil fire foregående ord. Hvert lengre treff blandes med fordelingen fra kortere treff. Ord og overganger må forekomme minst to ganger. Modellen har 2 890 ord, tre kontrollsymboler og 4 253 kontekster. Enkeltforekomster samles i et symbol for ukjente ord. Normaliseringen fra 14.8 kan dele navn med fremmede bokstaver i fragmenter. Et kjent ord er derfor ikke nødvendigvis et riktig norsk ord.

Fri generering trekker ett ord om gangen, demper gjentakelser blant de siste 16 ordene og stopper senest ved 24 ord inkludert starten. Av 100 forsøk med «stedet» og frø 150–249 endte 90 ved modellens sluttsymbol. Resten fikk punktum ved lengdegrensen. 99 ulike tekster, ingen identiske med hele treningssetninger og 37 av 826 sekvenser på seks ord forekom i treningen. Dette sier lite om grammatikk og mening.

Styrt generering rangerer og trekker blant håndskrevne setningsmønstre med utskiftbare ord. Første setning introduserer et sted. De neste gjenbruker tema og sted. Hvert mønster vurderes med gjennomsnittlig loggsannsynlighet per ord, inkludert sluttsymbolet. I 25 forsøk per tema fikk vi 100 forskjellige avsnitt og 207 ulike setninger av 300. Ingen av de 1 203 seksordssekvensene forekom i treningen. Dette er oppdiktede skisser. Stedsnavn, påstander og sammenhenger er ikke faktakontrollert.

## Måling av neste ord

Begge systemer rangerer bare ord i det kjente ordforrådet. Ukjente mål utelates fra målingene og beholdes som ukjent symbol i historikken. Referansen velger det vanligste ordet i treningen uavhengig av kontekst. Målingen gjelder ord og kan ikke sammenlignes direkte med tidligere tegnmålinger.

| Utvalg | Kjente mål av alle ord | Referanse | 15.0 | Bit per kjent ord før og etter |
|---|---:|---:|---:|---:|
| 125 teststeder | 2 814 av 3 750 | 258 | 659 | 8,7207 → 7,8629 |
| 326 ekstra steder | 7 128 av 10 778 | 645 | 1 237 | 8,5519 → 8,3489 |

Ved å regne ukjente ord som feil blir samlet treffsikkerhet på det ekstra utvalget 11,5 %. Ingen av teststedene bidrar til tellingene. Utvalgene er brukt i tidligere forsøk og er ikke en ny blindtest.

Gjenta med samme kildekopier som 14.8 og hele History-Go-manifestet fra etterkontrollen av 14.9. Bruk HISTORY_GO_ROOT og AHA_ROOT som dokumentert der.

```sh
node academy-lm-150.cjs --train > /tmp/academy-150-rebuilt.json
node academy-eval-150.cjs
AUDIT_149=1 node --test academy-lm-150.test.cjs
```
