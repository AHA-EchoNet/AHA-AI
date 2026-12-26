# AHA Training Academy 15.3 – to setninger og et styrt spørsmål

15.3 gjenbruker 15.1 og 15.2. Fri generering rangerer 36 forslag per setning. Den gir trekk for noen mulige språkfeil og prioriterer tematisk relevante ord og ord med samme fire første bokstaver. Andre setning starter med «Her». Ordforbindelser fra første setning forsterkes når de også finnes i temaprofilen. Enkelte gjentakelser får trekk. Ingen ny grunnmodell er trent.

## Utviklingsprøve

Seks temaer fra academy-eval-152.cjs, frø 152–171, åpningene «stedet» og «her», samme bakgrunn i begge setninger. 15.2 brukes to ganger uavhengig med frø n og n+1. 15.3 bruker de samme frøene og tar med første setning. Alle 120 avsnitt fra hver fri variant var forskjellige.

| Avsnitt av 120 | 15.2 | 15.3 |
|---|---:|---:|
| Tematreff i første setning | 97 | 99 |
| Tematreff i begge | 85 | 90 |
| Treff på ønsket tema og minst ett annet | 59 | 69 |
| Minst ett regelutslag | 56 | 24 |

Første utkast til 15.3 ga 63 treff i begge, 59 blandede og 7 med regelutslag. Neste utkast ga 73, 66 og 29. Vektene ble justert på disse samme eksemplene. Dette er utviklingstall. Målet for språkfeil bruker de samme reglene som rangeringen og kan gi både falske treff og oversette grove feil. Temamålet teller prefikser, også ved gjentakelser. To temaer kan passe sammen. Tallene dokumenterer ingen generell grammatisk eller semantisk forbedring. Temablanding er fortsatt et problem.

## Styrt spørsmål

academy-pairs-153.cjs bruker en manuelt valgt substantivliste. Den teller dokumenter med «A og B» etter tokenisering i de samme 2 394 treningsdokumentene som 15.2. Se ACADEMY_LM_15_2.md for kildehenvisninger. 125 ordpar er lagret. Begge ord må finnes i bakgrunnen eller dens lærte forbindelser. Ved manglende treff avstår funksjonen. Tre faste formuleringer lager en innledning og et oppfølgingsspørsmål. Disse bruker bare tema og frø. Ingen opplysninger om konkrete steder er verifisert.

De 120 forsøkene ga 33 ulike styrte tekster. 100 hadde tematreff i innledningen. Ingen hadde treff i begge setninger fordi spørsmålet viser tilbake med pronomen. Denne varianten er ikke direkte sammenlignbar med fri tekst.

## Reproduksjon

Node.js 22 eller nyere fra experiments/insight-bridge. For ny trening og full revisjon brukes eksterne kilder som i 15.2, med HISTORY_GO_ROOT og AHA_ROOT satt.

```sh
node academy-lm-153.cjs "stedet" "jernbanen stasjonen tog" 153
node --test academy-lm-153.test.cjs
node academy-eval-153.cjs
node academy-pairs-153.cjs > /tmp/academy-153-rebuilt.json
AUDIT_153=1 node --test academy-lm-153.test.cjs
```
