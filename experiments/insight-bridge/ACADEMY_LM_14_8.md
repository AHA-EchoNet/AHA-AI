# Academy 14.8 – norsk tekst med delord

Modellen forutsier neste tegn. På 125 teststeder traff den på 16 534 av 26 719 tegn (61,9 %). Den har fremdeles problemer med grammatikk og finner på ord og fakta. Bruk den som et lokalt språkeksperiment. Den er ikke koblet til hovedmodellen eller chatten.

## Prøv modellen

Kjør i mappen med modellen, med Node.js 22 eller nyere. Testet med Node.js 24.24.0. Ingen nedlasting eller ekstra pakker trengs for tekstgenerering.

```sh
node academy-lm-148.cjs "historien om "
node --test academy-lm-148.test.cjs
```

Kommandolinjen viser fortsettelsen på 240 tegn med fast frø 148. Funksjonen generate kan få en valgfri generator for tilfeldige tall, for eksempel random(147). Testene for kildefiler og ny trening er valgfrie når du prøver modellen uten eksterne data.

## Grunnlag og deling

Vi brukte samme deling på de 340 tidligere stedene. Av 880 nye kandidater ble 19 utelatt før treningen. Filteret avviser korte beskrivelser med færre enn ti ord, brukte ID-er og minst 60 % Jaccard-likhet mellom mengdene av sammenhengende femordssekvenser. Hver tiende av de 861 gjenværende stedene ble lagt i testsettet, med start på indeks 0. Manifestet inneholder det endelige utvalget med filstier, Git-objektidentifikatorer og testflagg. Ingen av de 125 teststedene brukes til å lære delord, vekter eller frekvenser.

De 1 076 treningsstedene suppleres med de tre korte AHA-linjene fra 14.7 og første fagavsnitt i 58 kapitler fra Skrivekunstakademiet. Fagene er historieskriving (16), journalistikk (16), retorikk (14) og skrivekunst (12). Det gir 241 398 normaliserte tegn per epoke. Normalisering, alfabet og tegnmål følger 14.7, inkludert at store bokstaver blir små. Vær oppmerksom på at enkelte navn mister aksenter.

## Modell

- Nettverket starter fra tilfeldige vekter med frø 148. Det trenes i ni epoker med 40 skjulte enheter og 32 tegn kontekst. Hvert dokument starter med tom kontekst fylt med mellomrom.
- 512 BPE-sammenslåinger læres innenfor ord i treningssettet. Den siste sammenslåtte enheten i det synlige ordprefikset gir en ekstra vektor til nettverket. Ved en enkelt sluttbokstav brukes bare tegnvektorene. Målet er fortsatt neste tegn.
- De 79 880 vektene lagres som 16-bits heltall med skala 8 192. En separat tabell lagrer 167 521 gjentatte tegnsekvenser av lengde 1–9 og antall forekomster av hvert påfølgende tegn.
- Hvert lengre treff i tabellen justerer fordelingen fra de kortere treffene. Den endelige sannsynligheten er 25 % fra nettverket og 75 % fra tabellen. Tabellen står for mye av gevinsten. Forsøket isolerer ikke virkningen av delord, kontekstlengde eller datamengde.
- Genererte tekster kan gjengi tekstfragmenter fra grunnlaget. Sjekksummen beskytter mot utilsiktet endring av modellfilen.

## Evaluering

Alle systemene måles fra tegn 13 i hvert dokument. Lengre kontekst fylles med mellomrom i starten. Hvert tegn teller likt. Den siste raden er en delmengde av de tre første radene, valgt ved å utelate tekster som deler minst én sekvens på fem bokstavord med treningssettet.

| Testgruppe | Tegn | 14.7 | 14.8 bare nettverk | 14.8 samlet | Bit per tegn før og etter |
|---|---:|---:|---:|---:|---:|
| 8 opprinnelige | 2 935 | 37,4 % | 43,0 % | 57,0 % | 3,1559 → 2,1363 |
| 30 fra 14.7 | 5 614 | 42,3 % | 48,7 % | 63,8 % | 2,9260 → 1,8312 |
| 87 nye | 18 170 | 37,7 % | 46,8 % | 62,1 % | 3,2149 → 1,9393 |
| Alle 125 | 26 719 | 38,7 % | 46,8 % | 61,9 % | 3,1477 → 1,9382 |
| 106 uten felles femordssekvenser | 21 928 | 39,0 % | 46,8 % | 61,2 % | 3,1296 → 1,9643 |

### Ord og gjenbruk

Begge modellene genererte 10 000 tegn for hvert av frøene 147–151 med starten «historien om ». Ord med minst tre bokstaver ble sammenlignet med samme utvidede treningsordforråd. Dermed er tallet for 14.7 ikke direkte sammenlignbart med 11,2 % fra forrige runde, som hadde ett frø og mindre ordforråd.

| Måling | 14.7 | 14.8 |
|---|---:|---:|
| Kjente ord | 627/5 295 (11,8 %) | 2 643/5 277 (50,1 %) |
| Kjente par av naboord, alle ordlengder | 104/6 340 | 1 111/6 607 |
| Kjente rekker på åtte ord | 0/6 310 | 0/6 577 |

Et ukjent ord kan være et riktig norsk ord. Fravær av åtteordsrekker i prøvene utelukker ikke memorering.

### Ordstilling og sammenheng

På 16 håndlagde setningspar med samme ord valgte modellen den grammatisk riktige varianten 6 ganger, mot 9 i 14.7. I 14.8 ble det 2/8 ved inversjon, 4/4 ved plassering av «ikke» i hovedsetninger og 0/4 i leddsetninger. En tydelig svakhet er forskjellen mellom «kirken er ikke åpen» og «fordi kirken ikke er åpen».

For 81 testtekster sammenlignet vi sannsynligheten for de første 24 tegnene i andre setning etter riktig førstesetning og etter førstesetningen i neste testtekst. 14.8 valgte riktig sammenheng 45 ganger og 14.7 valgte riktig 36 ganger. Setninger deles mekanisk ved punktum, utropstegn eller spørsmålstegn etterfulgt av mellomrom. Bare par med minst 32 og 25 tegn ble brukt. Målingen er usikker og sier lite om sammenheng i lengre tekst.

## Gjenta treningen og kontrollen

Utgangspunktet er AHA-EchoNet/AHA-AI på 07bcfcd26b8d247a18edca0f44533c8e4f937755 i experiments/insight-bridge. 14.7 får to ekstra eksporter, score og step, for måling med uendrede vekter. Ved bruk av den separate pakken legges filene over denne kopien. For full evaluering trengs også de opprinnelige 14.6-filene og academy-sources-144.json fra samme gren.

Bruk separate lokale utsjekkinger av Paradispartiet/History-Go på 173f3b2991fd53efe80be86539e3a2111bd3ef5d og EchoNetAHA/AHA-EchoNet på ef82671b801e1ed583f7757f525af1286682bd10. Før bruk kontrolleres hver kildefil mot Git-objektet i manifestet. Kildearkivene er ikke inkludert.

```sh
export HISTORY_GO_ROOT=/sti/til/History-Go
export AHA_ROOT=/sti/til/AHA-EchoNet
node academy-eval-148.cjs
RETRAIN_148=1 node --test academy-lm-148.test.cjs
node academy-lm-148.cjs --train > /tmp/academy-148-retrained.json
```

Testen sammenligner rekonstruerte vekter, delord og frekvenser. Hele den eksisterende testserien krever dessuten at AHA_CANONICAL_QUALITY_ROOT peker til en separat utsjekking fra canonical-quality-pin.json.
