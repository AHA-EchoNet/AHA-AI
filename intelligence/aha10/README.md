# AHA AI 10.0 – norsk dialogforsøk

En kausal Transformer trent fra tilfeldig start på to fiktive personprofiler
om gangen. Alle lag trenes med neste ord som mål fra første svarord til
sluttmarkør. Programmet legger inn et ekstra kildetegn foran forekomster
av siste kjente navn i spørsmålet i de to siste treningsfasene.
Det er eksplisitt hjelp til navnekobling. Ingen oppslag leverer svaret.
Dekoderen velger ordet med høyest sannsynlighet ved hvert steg.

Modellen har 1 275 200 parametere, fire lag, fire hoder, bredde 160,
RMS-normalisering, ReLU og plass til 64 symboler. Ordlisten har 113
symboler inkludert kontrolltegn. Det finnes 24 navn, 12 byer og 12 yrker.
Domenet omfatter én direkte replikk og én kort oppfølging. Bruk samme
personrekkefølge og syntaks som i eksemplene. Bytte av profil nullstiller
dialogen. Spørsmål med ord utenfor ordlisten blir avvist.

## Kjøring

Bruk Python 3.12 og NumPy 2.3.5 i denne mappen. Ingen modellnedlasting
eller andre biblioteker kreves for trening. Hver fase starter AdamW på nytt.

    export OPENBLAS_NUM_THREADS=1
    python -B -m unittest
    python -B train10.py base
    python -B train10.py focus base/step1200.npz --focus
    python -B train10.py multi focus/step1600.npz --multi
    python -B release10.py multi/step1200.npz
    python -B export10.py multi/step1200.npz demo.html --focus
    node smoke.cjs demo.html

Med den leverte NPZ-filen kan du hoppe over treningen og bruke

    python -B chat10.py AHA-AI-10.0.npz "Ada bor i Bergen og er lærer. Mats bor i Oslo og er baker." "Hvor bor Ada? Og Mats?" --focus

Den separate kontrollen med lengre trening uten navnemarkering starter
fra samme base. Den skal ikke kobles inn i hovedløpet.

    python -B train10.py long base/step1200.npz
    python -B evaluate10.py long/step3600.npz

## Tolkning av metrics.json

Hovedløpet er 1200 + 1600 + 1200 steg med 12 eksempler per steg.
48 000 presentasjoner er ikke nødvendigvis unike. Stegtallet i hver NPZ
gjelder den aktuelle fasen. Kontrolløpet deler de første 1200 stegene.

- before er tilfeldig start, phase er basen og long er kontrolløpet.
- focus og quant er navnemarkert mellommodell før og etter 8-bits kvantisering.
- release gjelder sluttmodellens kvantiserte vekter i NumPy. SHA-256 er
  beregnet på den tilhørende ukvantiserte NPZ-filen.
- exact bruker 200 fiktive situasjoner der navn–by og navn–yrke er holdt
  utenfor treningen. Samme situasjoner brukes med kjente og to andre
  spørsmålsmaler. Poeng krever hele svaret med riktig sluttmarkør.
- both_of_100 krever riktig før og etter et faktabytte. Kombinasjoner
  kan overlappe treningsdomenet. Hver av de to kategoriene har 100 par.
- turns er 400 nye uttrekk med utelatte kombinasjoner fra dialoggeneratoren.
- stress er fem formuleringer med 40 uttrekk hver. De er brukt i utviklingen.
  «Hva er yrket til …?» ble eksplisitt lagt inn i siste treningsfase.
  «Hvilken by er … hjemme i?» fikk bare 3 av 40 i sluttmodellen.
- Tallpar i exact, turns og stress er antall riktige og antall forsøk.

Den lengre kontrolltreningen alene ga svakere generalisering. Navnemarkering
og endret treningsplan ble prøvd samtidig. Forsøket isolerer ikke deres
individuelle effekt. Spørsmål utenfor domenet, generell samtale og
fagkunnskap er ikke dokumentert. Ingen History Go-data ble brukt.
HTML-filen har alle vektene innebygd. JavaScript-kontrollen bruker Node
og en enkel DOM-erstatning. Den dekker ikke grafisk gjengivelse.
