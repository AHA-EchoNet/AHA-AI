# AHA Training Academy 15.4 – ordstilling i to setninger

15.4 bruker ordmodellen fra 15.1, temagrafen fra 15.2 og språkreglene fra 15.3. Den nye modellen lærer rekkefølgen på grove ordgrupper. Ordlistene og endelsesreglene er manuelle. Modellen teller overganger med én til tre foregående grupper og glatter sannsynlighetene mot kortere sammenhenger. Den lagrer bare gruppetellinger og metadata.

## Kilder

academy-data-151.cjs og ACADEMY_LM_15_2.md beskriver de 2 394 opprinnelige dokumentene. academy-corpus-148.json angir versjoner, filstier og Git-identifikatorer for de fire undervisningsfilene i AHA. Fra historieskriving, journalistikk, retorikk og skrivekunst henter vi i tillegg linjer merket Eksempel eller Øvelse. Etter deduplisering gir det 85 nye tekstutdrag med 1 634 ord fra eksisterende kilder. Til sammen gir 2 479 tekster 12 783 setninger på minst fire ord. Bare ordstillingsmodellen trenes på utvidelsen.

## Generering

Hver setning har to trekninger med opptil 36 forslag hver, mot én trekning i 15.3. Andre trekning bruker frøet pluss 7 919. Poeng bygger på lokal ordrekkefølge, gruppemønstre, lengde, tema og språkregler. Bakgrunnen styrer ordforbindelser separat fra åpningen. Etter «Her» trekkes det blant annet for enkelte mønstre der forventet subjekt kan mangle. Dette er en grov regel uten full syntaktisk analyse. Flere forslag krever mer regnetid. Målingene isolerer ikke virkningen av hvert tiltak.

## Ordrekkefølge utenfor treningssettet

Fra den strenge kontrollgruppen i academy-holdout-149.cjs tar vi første kvalifiserte setning per dokument med minst sju ord, ulikt andre og tredje ord og ingen identisk tokenisert treningssetning. Vi bytter om ord to og tre uten å bruke ordgruppene i utvalget. Modellen favoriserte originalen i 188 av 310 par, ga lik skår i 88 og favoriserte endringen i 34. Med et halvt poeng for likhet blir det 74,8 %. Begge rekkefølger kan være gyldige. Kildene har vært brukt i tidligere evalueringer. Dette er en avgrenset test av ordstilling og gir ingen karakter for grammatikk i genererte avsnitt.

## Utviklingsmålinger

Seks temaer og prefikser fra academy-eval-152.cjs. Åpningsord utelates fra temamålingen. Blanding betyr treff på ønsket og minst ett annet tema i avsnittet. Regeltreff betyr minst ett utslag på faults fra 15.3. Begge modellene bruker disse reglene. Alle svar bestod av to setninger. Begge utvalg ble brukt ved justering av vektene.

| Åpning og frø | Versjon | Antall | Tema i begge | Blanding | Regeltreff |
|---|---|---:|---:|---:|---:|
| Stedet 152–171 | 15.3 | 120 | 90 | 69 | 24 |
| Stedet 152–171 | 15.4 | 120 | 80 | 45 | 10 |
| Parken, museet, huset 601–610 | 15.3 | 180 | 131 | 54 | 27 |
| Parken, museet, huset 601–610 | 15.4 | 180 | 148 | 49 | 9 |

Første utkast ga bare 54 og 71 treff i begge setninger. Endelig versjon har fortsatt tilbakegang for «stedet». Færre blandede avsnitt kan også skyldes manglende tematreff. Modellene kan fortsatt produsere ugrammatiske og uriktige opplysninger.

## Reproduksjon

Node.js 22 eller nyere fra experiments/insight-bridge. De to første kommandoene fungerer uten eksterne kilder. Resten krever HISTORY_GO_ROOT og AHA_ROOT som i 15.2.

```sh
node academy-lm-154.cjs "stedet" "jernbanen stasjonen tog" 154
node --test academy-lm-154.test.cjs
node academy-structure-154.cjs > /tmp/academy-154-rebuilt.json
node academy-eval-154.cjs
AUDIT_154=1 node --test academy-lm-154.test.cjs
```
