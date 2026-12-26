# Academy 14.5 – årsak og virkning over flere ord

Kjør i experiments/insight-bridge med Node 22 eller nyere.

```sh
node academy-spans-145.cjs > /tmp/academy-145.json
node --test academy-memory.test.cjs academy-*14*.test.cjs
```

En strukturert perseptron velger en sammenbindende frase på ett til fire ord og retning, eller avstår. Resten av utsagnet på hver side blir årsak og virkning. Modellen lærer av lokale ord, fraselengde og hele forbindelsesuttrykket. Den trenes i 15 epoker med frø 145. extract(model,s) gir normaliserte uttrykk eller null. Inndata over 64 ord avvises. guarded(model,s) legger på en valgfri manuell sperre for fem usikkerhetsord og nektelser. Ingen aktivering i chat, hukommelse eller generativ språkmodell.

Grunnlaget er 684 syntetiske eksempler og åtte annoterte utdrag fra seks stedsfiler. Filen academy-hg-145.json inneholder stier og Git-blob-ID fra Paradispartiet/History-Go. Hvert utdrag er kontrollert som sammenhengende tekst i originalfilen ved å sette sammen parts med mellomrom. Merkingen beskriver ordlyd, inkludert uttrykk for funksjon og endring. Historisk årsak er ikke verifisert. Stedsnavnene i prøven er Jernbanetorget, Akerselva og Brumunddal mølle.

Begge uttrykk og retning må stemme etter normalisering. Negativprøven krever avståelse.

| Utvalg | 14.4 | Uten HG | Med HG | Med HG og sperre |
|---|---:|---:|---:|---:|
| Utdrag fra andre steder | 0/6 | 2/6 | 5/6 | 5/6 |
| Kjente uttrykk | 0/4 | 2/4 | 3/4 | 3/4 |
| Virkning først | 0/4 | 4/4 | 4/4 | 4/4 |
| Nye forbindelsesuttrykk | 0/4 | 0/4 | 0/4 | 0/4 |
| Riktig avståelse | 8/8 | 7/8 | 6/8 | 8/8 |

14.4 kan bare returnere ett ord per rolle. Kontroll og hovedmodell bruker samme frø, men ulik datamengde endrer rekkefølgen. Fire av seks HG-utdrag er fra Akerselva. Modellen byttet om rollene og valgte feil tekstgrenser i utdraget om fabrikkgjerder. Den avstod ved alle fire nye forbindelsesuttrykk. Den manuelle sperren ble tilpasset etter gjennomgang av to feil i negativprøven og kan avvise gyldige påstander. Resultatene er utviklingsmålinger og krever uavhengig etterprøving.
