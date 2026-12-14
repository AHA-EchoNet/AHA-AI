# Micro 9.2 og 9.3 – omtale, forklaring og spørsmålsform

## 9.2

Vi tar utgangspunkt i de 360 oppgavene fra de 20 temaene i 9.0.
Det utvidede treningssettet legger til 360 oppgaver med samme temaer.
De tre nye malene bruker samme innledning, men varierer mellom støtte,
avvisning og ren omtale. De representerer 60 nye malbaserte avsnitt.
Ingen grunnvekter endres. Klassifikatorene tilpasses på nytt.

Vi gjenbruker kontrollene fra 9.1 og legger til 24 fiktive avsnitt
om åtte andre temaer. Begge emneordene står i alle innledningene.
Hver tekst får ett spørsmål i hver retning.

| Hybrid | Ordinære fra 9.1 | Byttet kilde | Løs omtale | Nye avsnitt |
|---|---:|---:|---:|---:|
| Opprinnelig | 28/48 | 24/48 | 5/16 | 27/48 |
| Utvidet | 29/48 | 26/48 | 13/16 | 26/48 |

På de nye avsnittene med manglende belegg økte antall korrekte
avståelser fra 14 til 16 av 16. På de avgjørbare spørsmålene gikk
treffene ned fra 13 til 10 av 32. Mer trening på omtale har en kostnad.

## 9.3

En regel tolker de fire kjente spørsmålsformene fra 9.0. Alle spørsmål
omformes til «Førte X til Y?». Ved negativ orientering bytter vi støtte
og motsigelse etter prediksjonen og bevarer utilstrekkelig grunnlag.
«Andre grunner enn» antas å utelukke den oppgitte årsaken. Denne antakelsen
kan svikte når flere årsaker virker sammen. Ukjente spørsmål avvises.
Modulen dekker bare hendelser skrevet med ett ord.

Normalisering fjerner dupliserte treningsrader, slik at 360 og 720 blir
60 og 120. Testfasiten brukes ikke ved omskrivingen. De to retningene
blir konsistente gjennom regelen. Parresultatene må derfor ikke tolkes
som selvstendig lært negasjonsforståelse.

En ekstra prøve har åtte nye emner med 24 fiktive avsnitt og 48 spørsmål.
Tekstene ble skrevet etter 9.2 og brukt til evaluering. Spørsmålsformen
er kjent for regelen. Dette er en intern sammenligning.

| Metode | Vanlig | Omskrevet | Utvidet | Utvidet og omskrevet |
|---|---:|---:|---:|---:|
| Tegntrigrammer | 24 | 28 | 23 | 30 |
| Nevrale trekk | 17 | 18 | 16 | 18 |
| Hybrid | 24 | 30 | 26 | 26 |

Tallene er riktige svar av 48. Gevinsten er ustabil. Ved omskriving
på de første nye avsnittene i 9.2 falt opprinnelig hybrid fra 27 til 22.
Ingen metode er valgt for produksjon. Matrisene viser fasit per rad og
svar per kolonne i rekkefølgen støtte, motsigelse og utilstrekkelig belegg.

## Lokal kjøring

Bruk miljøet fra MICRO73.md.

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:/tmp
    python -B -m unittest
    python -B mention92.py /tmp/frozen
    python -B normalize93.py /tmp/frozen
    python -B independent93.py /tmp/frozen
    python -B checklist92.py /sti/til/History-Go /sti/til/review.json

Resultatene finnes i results92.json, results93.json og fresh93.json.
Sjekklisten er en separat lokal kontroll. Den viser manglende godkjenninger
og endrede fil- eller spørsmålsavtrykk per ID mens vurderingen pågår.
Den skriver ingen godkjenninger og erstatter ikke den endelige kontrollen.
Ingen av forsøkene bruker History Go-tekst til trening.
