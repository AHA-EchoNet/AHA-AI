# Academy 14.6 – generativ tegnmodell

Kjør i experiments/insight-bridge med Node 22 eller nyere.

```sh
node academy-lm-146.cjs > /tmp/academy-146.json
node academy-lm-146.cjs "Oslo er "
node --test academy-lm-146.test.cjs
```

Selvstendig forsøk fra tilfeldig initialisering med frø 146. Fem foregående tegn velger fem posisjonsavhengige vektorer som summeres før tanh og en softmax over 45 tegn. 4320 vekter, 10 epoker med stokastisk gradientnedstigning. Tegn utenfor alfabetet blir mellomrom. Ny kontekst ved hvert dokument.

Sett HISTORY_GO_ROOT til lokal History-Go-kopi for trening og full evaluering. Uten den kan bare inferens og tester uten råtekst kjøres. Manifestet lagrer kun referanser. Treningen bruker desc fra posisjon 20–59 i manifestet til Paradispartiet/History-Go (nullbasert). Stier og Git-blob-ID er lagret. Hver femte fil fra og med 20 holdes utenfor trening. 32 treningssteder og tre korte README-linjer fra AHA i academy-sources-144.json gir 11195 neste-tegn-mål per epoke. Åtte teststeder gir 2991 mål. Tidligere Academy-forsøk kan ha sett noen steder. Ingen tidligere vekter importeres.

| Test | Bit per tegn | Riktig neste tegn |
|---|---:|---:|
| Før trening | 5,4937 | 44 |
| Etter én epoke | 3,6473 | 780 |
| Etter ti epoker | 3,2465 | 1077 |
| Bigram med 0,5 utjevning | 3,6186 | – |

Lavere er bedre for bit per tegn. Treningssettet endte på 2,8305. Resultatene gjelder ett frø og få tekster fra Oslo. Generering trekker fra hele fordelingen og gir ofte meningsløse ord. Modellen er ikke koblet til chat, årsaksanalyse eller hovedmodellen.
