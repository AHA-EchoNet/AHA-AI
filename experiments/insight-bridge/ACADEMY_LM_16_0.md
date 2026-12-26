# AHA Training Academy 16.0 – nevral tegnmodell

En ny selvstendig nevral modell med trenbare tegninnleiringer, 32 tegn kontekst, 64 skjulte enheter med tanh og softmax. 28 105 trenbare parametere. NumPy implementerer fremoverberegning, gradienter og Adam. Ingen ekstern modell eller forhåndstrente vekter. Dette er en liten forskningsmodell; tidligere 14.7 og 14.8 inneholder også nevrale komponenter.

## Trening

Kildene er 15.9-korpuset (ACADEMY_LM_15_9.md). 4 971 dokumenter for optimalisering og 261 tilfeldige dokumenter for validering, valgt med frø 160. Valideringsdelingen er per tekst, ikke per sted. Ingen av de 294 strenge testdokumentene brukes til optimalisering eller valg av checkpoint. Første forsøk stoppet på 3 000 steg; treningen ble deretter forlenget til 15 000 med samme frø. Holdout-resultatet fra første forsøk var kjent før forlengelsen. Beste checkpoint etter validering ble steg 14 750. Batchstørrelse 128, læringsrate 0,0025. Modellert 45 tegn. Vektene lagres som desimaltall med seks desimalers avrunding og måles på nytt etter innlasting.

| Samme 71 166 testtegn | Biter/tegn | Neste tegn riktig |
|---|---:|---:|
| Bigram, samme optimaliseringsgrunnlag | 3,667 | 22,10 % |
| Trigram, samme optimaliseringsgrunnlag | 3,089 | 34,60 % |
| 14.7, tidligere frosset modell | 3,480 | 32,55 % |
| 14.8, bare nevral komponent | 3,005 | 40,27 % |
| 14.8, hybrid | 2,411 | 53,58 % |
| 16.0 | 3,070 | 38,73 % |

Alle metrikker teller hvert tegn, også begynnelsen på et dokument. Ved begynnelsen fylles den manglende konteksten med mellomrom. 14.8s statistiske del bruker den faktisk tilgjengelige konteksten. 14.7 og 14.8 har andre treningskorpus. 16.0 slår bigram, trigram og 14.7 i denne målingen, men taper mot 14.8. Generert tekst inneholder fortsatt mange ikke-ord. Den gamle modellen og fritekstforsøkene beholdes. Ingen produksjonsintegrasjon eller påstand om menneskelig språkforståelse.

## Reproduksjon

Node.js 22+ for bruk og en Python 3 med NumPy 2.x for trening. Bruk de låste kildemappene i tidligere dokumentasjon. Kjør fra experiments/insight-bridge.

```sh
node academy-neural-160.cjs "historien om "
node --test academy-lm-160.test.cjs
# Lokal, privat treningsfil. Ikke legg denne i Git.
node academy-corpus-159.cjs --private > /tmp/aha-private-159.json
OPENBLAS_NUM_THREADS=2 python academy-neural-160.py --train /tmp/aha-private-159.json --steps 15000
node academy-compare-160.cjs
```

Målinger lagres i academy-metrics-160.json og academy-compare-160.json. Ingen råtekster publiseres i denne pakken. Modellen kan likevel memorere deler av treningsmaterialet, slik andre små språkmodeller kan. Bruk generert tekst som uverifisert utkast.
