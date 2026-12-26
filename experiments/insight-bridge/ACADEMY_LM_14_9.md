# Academy 14.9 – ordstilling og sammenheng

14.9 legger tre små, trente modeller oppå det fryste forsøket fra 14.8. Den første vurderer rekkefølgen på ord. Den andre vurderer hvilken tekst som hører hjemme foran en fortsettelse. Den tredje foreslår en rekkefølge på hele setninger. Fri tegngenerering og chat er uendret.

## Prøv lokalt

Kjør i experiments/insight-bridge med Node.js 22 eller nyere.

```sh
node academy-lm-149.cjs 'I dag skolen står tom. De ikke har flyttet. Vi venter fordi kirken er ikke åpen.'
node academy-paragraph-149.cjs --order 'Bakeriet står ved elva.' 'I dag er det åpent.' 'Bakeriet åpnet i 1920.'
node --test academy-lm-149.test.cjs
node academy-eval-149.cjs
```

Det første eksemplet gir «I dag står skolen tom. De har ikke flyttet. Vi venter fordi kirken ikke er åpen.» Eksemplene er konstruert. Forslagene må vurderes av en leser. Ingen innholdsfiler skrives.

## Ordstilling

En liten håndskrevet ordliste merker kjente verb, adverb, innledende uttrykk og underordningsord. En lineær modell lærer vekter på grupper av disse merkene med en parvis logistisk tapsfunksjon. 264 syntetiske kontraster kommer fra 12 grunnsetninger. Rangeringen kombinerer forskjellen i syntakspoeng med en begrenset forskjell i tegntap fra 14.8. Ingen komplette testsetninger inngår i treningsparene. Ordlisten og de grammatiske mønstrene er derimot delvis felles. Testene er utviklingsmål, ikke en uavhengig norskprøve.

| Prøve | Antall | 14.8 riktig | 14.9 riktig | Nøyaktig rettet fra feil tekst |
|---|---:|---:|---:|---:|
| Opprinnelige par | 16 | 6 | 16 | 16 |
| Inversjon etter innledende uttrykk | 16 | 5 | 11 | 8 |
| Nekting i hovedsetning | 16 | 11 | 15 | 12 |
| Nekting i leddsetning | 16 | 5 | 13 | 12 |
| Utdrag fra teststeder med ombyttede førsteord | 52 | 46 | 52 | 0 |

De 48 nye parene består av tre varianter av 16 grunnsetninger. I 39 tilfeller rangerte modellen riktig alternativ høyest. Den foreslo riktig retting i 32 tilfeller. Ingen av de 116 opprinnelige, antatt riktige tekstene ble endret. De 52 stedsutdragene er en mekanisk test av ordbytte, uten uavhengig grammatisk fasit. Forslagsfunksjonen bytter høyst to tilstøtende ord per enkel setning og retter ikke ombyttede førsteord. Den avstår ved blant annet spørsmål og sammensatte uttrykk den ikke håndterer. Ukjente verb, frie adverb og lange setningsledd er fortsatt vanskelige.

## Fra setning til avsnitt

Modellene for sammenheng lærer fra treningsdelen i 14.8. Tekst deles mekanisk etter punktum, spørsmålstegn og utropstegn. Det kan gi feil ved datoer og forkortelser. Begge modellene trenes uten tegnmodellens poeng fordi 14.8 har sett disse treningsdokumentene.

- 680 dokumenter gir 4 080 kontraster med både korte og hele fortsettelser. Modellen bruker gjenbruk av ord, bokstavsekvenser og årstall. Ved lik poengsum avgjør 14.8. På 81 testpar fant 14.9 riktig foregående tekst 56 ganger med 24 tegn av fortsettelsen og 61 ganger med hele fortsettelsen. 14.8 fikk henholdsvis 45 og 46. Tegnmodellen avgjorde 35 og 7 tilfeller.
- Første forsøk med samme modell til avsnittsrekkefølge ga 13 av 30. En egen modell ble derfor trent på å skille opprinnelig rekkefølge fra ombytting av andre og tredje setning. Den bruker blant annet tidsmarkører, årstall, pronomen og ordlikhet. Av 211 avsnitt ble 168 brukt til trening og 43 til intern validering med frø 149. Modellen valgte riktig i 24 av 43 valideringsavsnitt. På de 30 tidligere undersøkte testavsnittene fikk den 28 av 30 mot 14 av 30 for 14.8. Det høye tallet er usikkert og må etterprøves på nye tekster.
- Bare med --order foreslås endret setningsrekkefølge. Første setning ligger fast. Alle rekkefølger av resten sammenlignes. Det tillates 2–8 setninger, mens målingene gjelder tre. Teksten kan fremdeles få feil kronologi eller forvekslede referanser. Poengforskjellen er ikke en sannsynlighet.

## Gjenta forsøket

Bruk samme kildeversjoner og miljøvariabler som i ACADEMY_LM_14_8.md. Ingen nye råtekster fra kildene følger med. Kjør uten kildekopiene for å teste bare syntaks og de lagrede modellene.

```sh
node academy-lm-149.cjs --train > /tmp/syntax149.json
node academy-context-149.cjs --train > /tmp/context149.json
node academy-order-149.cjs --train > /tmp/order149.json
node academy-eval-149.cjs
node --test academy-lm-149.test.cjs
```

Vekter, treningskode og målinger er versjonert separat. Testene sjekker at vektene kan gjenskapes, at kandidatene består av de samme ordene, at 14.8 gir de opprinnelige resultatene og at setninger ikke faller ut.

## Etterkontroll på nye stedsbeskrivelser

Modellene ble fryst i commit 44c8b8cc0493be312fda96a6d08569f7dc546a73 før vi målte på den siste delen av stedsmanifestet. Denne kontrollen gir et bedre grunnlag for å vurdere om resultatene kan gjentas enn de 30 tidligere avsnittene.

Vi utelot alle 1 220 kandidater som ble undersøkt i 14.8. Blant de 332 gjenstående kunne vi bruke 326 med ID, beskrivelse på minst ti ord og unik ID og tekst. En strengere delmengde på 310 beskrivelser deler ingen sekvens på fem bokstavord med de tidligere trenings- eller testtekstene. Modellene er uendret.

| Oppgave | Utvalg | 14.8 | 14.9 |
|---|---:|---:|---:|
| Velg riktig foregående setning ut fra 24 tegn | 232 | 96 | 148 |
| Velg riktig foregående setning ut fra hele neste setning | 232 | 98 | 178 |
| Gjenopprett rekkefølgen på setning to og tre | 159 | 87 | 84 |
| Foregående setning, hel fortsettelse, strengere utvalg | 217 | 89 | 167 |
| Avsnittsrekkefølge, strengere utvalg | 149 | 82 | 78 |

Ved valg av foregående setning kom det andre alternativet fra neste kvalifiserte dokument i manifestrekkefølgen, med første dokument etter siste. På de 232 parene avgjorde tegnmodellen 84 likestillinger for den korte fortsettelsen og 13 for den hele. Oppgaven kan løses delvis ved hjelp av stedsnavn og gjentatte ord. Den viser ikke at modellen skriver sammenhengende norsk.

I avsnittstesten var første setning fast. De siste to ble prøvd i begge rekkefølger. Den nye avsnittsmodellen ga færre riktige svar enn 14.8 i begge utvalgene. Vi anbefaler derfor at denne funksjonen forblir et manuelt eksperiment. De 28 av 30 fra utviklingsprøven holder ikke som forventet treffsikkerhet på nye tekster.

Med samme miljø som ved gjentatt trening og hele History-Go-kopien fra 14.8 kan etterkontrollen kjøres slik.

```sh
node academy-holdout-149.cjs
AUDIT_149=1 node --test academy-holdout-149.test.cjs
```

Filen med resultater inneholder kun kontrollsummer og summerte målinger. Tekstene leses fra den lokale kildekopien.

## Tillegg til 14.9 – forsiktig vurdering av tre setninger

Denne valgfrie modellen holder den første setningen fast. Den vurderer om de to neste bør bytte plass. Bare ved en tydelig forskjell i poeng gir den en anbefaling. Forskjellen er ikke en sannsynlighet.

Modellen er trent på 211 avsnitt med femdelt kryssvalidering. Vi prøvde grenser fra 0,25 til 2. Det første kravet om minst 30 vurderinger og 80 % riktige ble ikke oppfylt. Før vi kjørte etterkontrollen justerte vi minste dekning til 10 % av avsnittene. Det ga grensen 1,0 og 21 riktige blant 24 vurderinger på treningsdelen. Tallene fra denne kalibreringen er ikke en uavhengig test.

| Utvalg | Riktig ved tvunget valg | Vurdert over grensen | Riktig blant vurderte |
|---|---:|---:|---:|
| Utviklingsprøve | 24/30 | 7 | 7 |
| Utvidet etterkontroll | 84/159 | 11 | 9 |
| Uten delte femordssekvenser | 78/149 | 11 | 9 |

Ved tvunget valg er resultatet på 159 avsnitt uendret fra den første avsnittsmodellen. Av 159 avsnitt fikk 148 ingen anbefaling. To av elleve anbefalinger var feil. Dette er for lite grunnlag til å bruke automatisk omorganisering. Den utvidede prøven var kjent fra tidligere undersøkelser og ble ikke brukt i tilpasningen av vektene. Funksjonen er et separat eksperiment. Originalmodellen er bevart.

Kjør med tre hele setninger som argumenter. Resultatet inneholder handlingen keep, swap eller abstain og en kopi av setningene i foreslått rekkefølge. Ved abstain beholdes inngangsrekkefølgen uten anbefaling.

```sh
node academy-sequence-149.cjs 'Bakeriet står ved elva.' 'I dag er det et bibliotek som åpnet i 1990.' 'Bakeriet ble grunnlagt i 1900.'
node academy-sequence-149.cjs --train > /tmp/sequence149.json
node academy-sequence-eval-149.cjs
AUDIT_149=1 node --test academy-sequence-149.test.cjs
```
