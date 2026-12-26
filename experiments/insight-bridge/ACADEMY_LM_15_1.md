# Academy 15.1 – fri fortsettelse med større ordforråd

15.1 er et eget statistisk forsøk uten faste setningsmønstre. Det bruker tellemetoden i 15.0. Den kan se inntil fire foregående ord ved beregning av neste ord. Verken 15.0, chat eller hovedmodellen endres.

## Kilder og avgrensning

Samme Git-versjoner og testdeling som 14.8 og 14.9. Vi beholder 1 137 treningsdokumenter, leser popupDesc fra de 1 076 treningsstedene og inkluderer fagverk.article fra 177 av dem med status curated. Fire håndbøker fra Skrivekunstakademiet på ef82671b801e1ed583f7757f525af1286682bd10 supplerer materialet. Filstier og Git-identifikatorer ligger i academy-data-151.cjs og de tidligere manifestene. De 125 og 326 teststedene bidrar ikke til trening. Ulike steder kan likevel dele formuleringer. Vi bruker 2 394 dokumenter med 195 325 ordforekomster etter normalisering. Tall og tegnsetting faller bort, og navn kan bli delt.

Modellfilen inneholder ord, frekvenser, gjentatte overganger og et Bloom-filter for ordsekvenser. Råtekster er utelatt. Treningsord og korte fraser kan gjenkjennes. Filteret gir ingen garanti for anonymitet.

## Generering

Start med ett til åtte ord. Modellen prøver 36 fortsettelser og foretrekker lengre treff med tidligere kontekst og omtrent ti ord. Den legger bare til ord etter observerte overganger, unngår gjentatte ordpar og krever et ord fra en kort liste med verb og et lært sluttsymbol. Enkle ordregler fjerner blant annet noen ufullstendige tidsuttrykk. Filteret stopper nye sekvenser på seks ord som kan ha forekommet i treningen. Det kan også avvise nye sekvenser ved en feil. Startteksten kontrolleres ikke for kopiering. Modellen kan avstå. Verken sannhetsinnhold, tegnsetting eller grammatikk er sikret.

## Målinger

Vi bruker samme ordposisjoner for begge modeller. Ukjente ord regnes som feil i samlet treff. For felles ord teller vi bare mål som finnes i begge ordforråd.

| Måling | 15.0 | 15.1 |
|---|---:|---:|
| Ordforråd | 2 890 | 11 692 |
| Lagrede kontekster | 4 253 | 25 759 |
| Kjente mål på 326 steder av 10 778 | 7 128 | 8 652 |
| Treff på alle 10 778 mål | 1 237 | 1 475 |
| Treff på 7 128 felles mål | 1 237 | 1 438 |
| Treff på 125 steder av 3 750 | 659 | 666 |
| Treff på 2 814 felles mål i samme gruppe | 659 | 655 |

Ti starttekster og frø 150–249 ga 100 svar fra hver modell. 15.1 ga 97 ulike svar, mot 100 i 15.0. Gjentatte ordpar innen samme svar falt fra fire svar til null. I det utvidede treningsgrunnlaget fant vi 80 av 884 seksordssekvenser fra 15.0 og ingen av 387 fra 15.1. Ingen hele svar var identiske med treningssetninger. Før filteret og de siste ordreglene fant vi 52 av 473 seksordssekvenser i en utviklingsprøve. Utvalgene er brukt før og resultatene er ikke uavhengig validering. 15.1 gir kortere svar og kan fortsatt kombinere uforenlige opplysninger.

## Reproduksjon

Kjør fra experiments/insight-bridge med Node.js 22 eller nyere. Bare trening og full evaluering krever eksterne kildekopier. Sett AHA_ROOT og HISTORY_GO_ROOT som for 14.8 og bruk hele History-Go-kopien for etterkontrollen.

```sh
node academy-lm-151.cjs "teksten" 157
node academy-lm-151.cjs --train > /tmp/academy-151-rebuilt.json
node academy-eval-151.cjs
AUDIT_151=1 node --test academy-lm-151.test.cjs
```
