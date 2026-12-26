# AHA Training Academy 15.2 – tematisk bakgrunn

15.2 bygger på den lagrede ordmodellen fra 15.1. De lokale overgangene bruker opptil fire ord. De siste 32 ordene i bakgrunnen og starten til sammen påvirker trekningen og rangeringen av setninger. Tidligere setninger må sendes inn eksplisitt.

## Trening og kilder

Samme 2 394 dokumenter som i 15.1. Se academy-data-151.cjs for håndbøker og utvalg, academy-corpus-146.json, academy-corpus-147.json og academy-corpus-148.json for kildehenvisninger, og ACADEMY_LM_15_1.md for avgrensninger. Teststeder inngår ikke i treningsutvalget. Modellen lagrer ord-ID-er og vekter for 70 596 rettede forbindelser fra 4 688 ord. Den bruker samme ordindeks som academy-151.json.

Vi teller to ord sammen høyst én gang per dokument. Ord må ha minst fire tegn og forekomme i minst fire dokumenter og høyst 17 % av dokumentene. Par må opptre sammen i minst tre dokumenter. Vekten kombinerer punktvis gjensidig informasjon og cosinuslikhet, nedjustert for få observasjoner. Hvert ord beholder opptil 24 naboer. Bakgrunnsord kan også gjentas direkte. Dette kan forsterke tilfeldige forbindelser og blande temaer.

## Valg mellom to fortsettelser

Første og andre setning må begge ha minst seks ord. Andre setning sammenlignes med andre setning fra neste kvalifiserte dokument, med omløp. Vi måler samme 15.2-skår med to ulike vinduer. Uavgjort gir et halvt poeng. Den strenge delmengden inngår i tilleggssettet.

| Utvalg | Par | 4 ord, rett / likt | Poeng | 32 ord, rett / likt | Poeng |
|---|---:|---:|---:|---:|---:|
| Opprinnelig | 78 | 19 / 42 | 51,3 % | 52 / 7 | 71,2 % |
| Tillegg | 228 | 36 / 159 | 50,7 % | 91 / 80 | 57,5 % |
| Strengt | 213 | 35 / 143 | 50,0 % | 80 / 76 | 55,4 % |

På det strenge utvalget velger 32 ord feil i 57 par og gir lik skår i 76. Fjerner vi alle ord fra første setning i begge alternativene før skåring, blir resultatet 90 riktige og 73 like. Utvalgene er brukt tidligere. Rekkefølge og valg av distraktor kan påvirke resultatene. Testen måler rangering, og sier lite om grammatikk og faktisk sammenheng i generert tekst.

## Utviklingsprøve

Seks temaer med starten «stedet» og frø 152–171. 15.1 får bare starten og de samme 20 svarene vurderes mot hvert tema. 15.2 får i tillegg tre temaord. Enkle ordprefikser gir 7 av 120 treff for 15.1 og 97 for 15.2. I 52 av de 97 finnes minst ett treff utenom de tre oppgitte ordene. 42 av 97 har også treff på et annet tema. For teater er alle 18 treff direkte gjentakelser. Prefikser kan gi feiltreff og flere temaer kan passe sammen. Prøven måler styrbarhet med ekstra informasjon. Den dokumenterer ingen bedring i faktapresisjon.

## Kjøring

Bruk Node.js 22 eller nyere i experiments/insight-bridge. Første og andre kommando fungerer uten eksterne kilder. Full kontroll krever HISTORY_GO_ROOT og AHA_ROOT som i 15.1 og hele History-Go-kopien for 14.9.

```sh
node academy-lm-152.cjs "stedet" "jernbanen stasjonen tog" 152
node --test academy-lm-152.test.cjs
node academy-lm-152.cjs --train > /tmp/academy-152-rebuilt.json
node academy-eval-152.cjs
AUDIT_152=1 node --test academy-lm-152.test.cjs
```
