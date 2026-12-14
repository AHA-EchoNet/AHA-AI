# Micro 9.4 og 9.5 – medvirkning og eneårsak

Modulen er et separat regelbasert forsøk. For «Bidro X til Y?» er det
tilstrekkelig at teksten angir X som en årsak. For «Var X den eneste
årsaken til Y?» kreves uttrykkelig støtte for at årsaken var den eneste.
En kilde som sier at en annen, distinkt faktor bidro, taler mot at X
var eneste årsak. Den utelukker ikke at X også bidro.

    from causes94 import answer
    text = "Frost bidro til lekkasjen. Høyt trykk bidro til lekkasjen."
    answer(text, "Bidro frost til lekkasjen?", extended=True)
    answer(text, "Skyldtes lekkasjen bare frost?", extended=True)

Første svar blir yes med første setning som belegg. Andre svar blir no
med andre setning som belegg. Andre utfall er unknown og conflict.
Hvert belegg har originaltekst, tegnstart og eksklusiv slutt.
Ingen slutning om fravær trekkes fra manglende omtale.

## Måling

Kjør fra denne katalogen med Python 3.

    python -B -m unittest
    python -B check94.py
    python -B natural95.py
    python -B probe95.py

check94 kan ta en lokal History Go-mappe som argument. Den bruker samme
tre steder og revisjon som 7.6, sjekker medvirkning og manglende belegg
for eneårsak og skriver kun summer. Ingen stedstekst brukes til trening.

| Kontroll | Resultat |
|---|---:|
| 8 temaer med 8 maler og 2 spørsmål | 128/128 |
| Kontrollerte tekstposisjoner i maltesten | 96 |
| Historiske kontrolltekster, 3 steder | 6/6 |
| 16 egne avsnitt før og etter utvidelser | 23/32 og 32/32 |
| 12 kontrastpar før og etter feilretting | 18/24 og 23/24 |

18 av 24 er den første målingen med utvidede regler før vi så på
feilene i probe95. Den nåværende koden viser den rettede versjonen
og en enklere basisvariant. Etter gjennomgang av feilene la vi til
uttrykk for to årsaker, medvirkning og «det var utelukkende … som».
Ingen av de to resultatene etter retting er uavhengige anslag.
Den gjenværende feilen er en avståelse ved en omskriving av hvordan
regn fylte en dam.

## Begrensninger

Bruk bare korte, kontrollerte tekster med entydige årsaksnavn.
Modulen tolker ulike navn som ulike faktorer og kan derfor feile ved
synonymer, pronomen og sammensatte uttrykk. Den kan overse forbehold
eller motstrid i ukjente formuleringer. Skillet mellom flere hendelser
med samme navn håndteres ikke. Verken grunnvekter eller produksjonsruting
ble endret. Korrekte tekstposisjoner er ingen garanti for riktig tolkning.
