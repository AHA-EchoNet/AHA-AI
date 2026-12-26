# Academy 15.5 – ordklasser og sammenheng

15.5 utvider rangeringen i 15.4. Den bruker samme ordmodell, ordstillingsmodell og temagraf. En ny tabell gir 2 474 ord i restgruppen X én sannsynlig funksjon. N betegner 2 231 mulige substantiver, B 190 infinitiver og V 53 finitte verb. Dette er statistiske anslag fra nabogrupper og endelser. Minst tre observasjoner må støtte klassen og utgjøre minst to tredjedeler av signalene. Tabellens nøkler er ordindekser fra 15.1.

## Kilder

I tillegg til 2 479 treningsenheter fra 15.4 bruker vi 1 538 unike setninger med 21 012 ord fra 177 History Go-steder. Vi tar bare med treningssteder med kuratert fagverk. Feltene er intro, lenses.prompt og lenses.evidence. Vi fjerner setninger under fem ord og tokeniserte duplikater. academy-155.json inneholder kildebaner, Git-identifikatorer og antall nye setninger per sted. Tidligere kilder er beskrevet i ACADEMY_LM_15_4.md. Bare ordklassetabellen bruker utvidelsen.

## Hva endres?

Rangeringen premierer blant annet mønstre med mulig subjekt og finitt verb, og forbindelser mellom mulige substantiver i første setning og andre ord i neste. En grafkant betyr at ord forekommer sammen i treningsdokumenter. Det gir ingen garanti for logisk sammenheng. Tillegget i 15.4 er en valgfri funksjon for poengjustering. Standardoppførselen er bevart.

| Måling i 300 avsnitt | 15.4 | 15.5 |
|---|---:|---:|
| Tema i begge setninger | 228 | 237 |
| Treff på flere temaer inkludert ønsket | 94 | 87 |
| Minst én grafkant mellom setningene | 279 | 294 |
| Utslag på språkreglene | 19 | 24 |

Samme seks temaer, fire åpninger og frø som i 15.4. Disse utviklingseksemplene har vært brukt før. Grafen brukes også til rangering. Flere regelutslag og faktiske ugrammatiske svar gjør at vi ikke kan konkludere med bedre grammatikk.

På 60 manuelt valgte ordroller ga den nye tabellen 40 treff på ordformen og 38 samsvar med valgt rolle. Den dekket bare fire av 20 finitte verb. «Lærer» og «reiser» fikk en annen rolle enn forventet i ett tilfelle hver. Prøven er liten og tar ikke hensyn til setningskontekst.

## Utkast til integrasjon

draft(g, {methodId, opening, topic, seed}) i academy-lm-155.cjs tar imot en lokal bestilling. Den returnerer metode-ID, versjon, tekst og status draft eller incomplete med requiresReview satt til true. Metode-ID følger bestillingen uten å styre ordvalget. Ingen produksjonskobling, automatisk godkjenning eller innsending til trening. Grensesnittet må avstemmes med Skrivemotor før drift.

## Kjøring

Node.js 22 eller nyere i experiments/insight-bridge. De to siste kommandoene krever HISTORY_GO_ROOT og AHA_ROOT som i 15.4.

```sh
node academy-lm-155.cjs "stedet" "kirken kirkegård prest"
node --test academy-lm-155.test.cjs
node academy-eval-155.cjs
node academy-roles-155.cjs > /tmp/academy-155-rebuilt.json
AUDIT_155=1 node --test academy-lm-155.test.cjs
```
