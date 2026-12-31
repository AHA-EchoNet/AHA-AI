# Micro 9.0 og 9.1 – norske spørsmål med kildebelegg

Hvert avsnitt får et positivt og et negativt spørsmål. Klassene er støtte,
motsigelse og utilstrekkelig belegg. Fasiten angir om innholdet i
spørsmålet støttes av teksten. Alle nye avsnitt er fiktive.

## 9.0 – tre metoder under samme vilkår

Vi bruker 20 emner fra 8.5 og utelater ett om gangen. Hver runde har
342 treningsoppgaver (19 emner, tre avsnitt, tre spørsmålsformer og
to retninger). Den fjerde formen bruker «andre grunner enn» og holdes
utenfor treningen. Vi tolker frasen som at den oppgitte årsaken avvises.
Dette forutsetter én hovedårsak. Alle fire former gjenbruker samme
avsnitt. Antall uavhengige tekster er 60.

For spørsmål og kilde beregnes sentrert cosinuslikhet mot treningsdata.
Tegntrigrammer får ordforråd fra treningsdelen. Nevrale verdier bygger
på gjennomsnitt av tre likhetskjerner fra frosne Micro-modeller.
Begge bruker summen av de to likhetene og produktet deres.
Hybrid gir de to kjernene lik vekt før kjerneregresjon med 0,01 i
regularisering. Ingen modellvekter overskrives.

| Metode | Form 1 | Form 2 | Form 3 | Ny form | Riktig på alle fire |
|---|---:|---:|---:|---:|---:|
| Tegntrigrammer | 88 | 87 | 88 | 76 | 70 |
| Nevrale representasjoner | 47 | 42 | 49 | 48 | 22 |
| Hybrid | 71 | 67 | 74 | 65 | 49 |

Alle tall er av 120. Matrisene viser fasit per rad, svar per kolonne.
Consistent teller like svar på alle fire former, inkludert konsekvente feil.

## 9.1 – nye emner og bytte av kilder

Tren på alle 20 emner og test på åtte nye med den fjerde formen.
Ved kildebytte får spørsmålet et avsnitt fra neste emne. En tredje
kontroll nevner den mulige årsaken i et vedlegg uten å bekrefte den.

| Metode | Riktige av 48 | Avstår ved kildebytte av 48 | Avstår ved løs omtale av 16 |
|---|---:|---:|---:|
| Tegntrigrammer | 32 | 20 | 12 |
| Nevrale representasjoner | 18 | 34 | 8 |
| Hybrid | 28 | 24 | 5 |

Etter første resultat la vi til et diagnostisk filter som krever at
minst ett av de to forhåndsoppgitte emneordene deler fem første
bokstaver med et ord i teksten. Med filteret avstår alle metodene ved
alle 48 emnebytter. På ordinære oppgaver faller resultatene til 30, 18
og 26. Ved løs omtale er de uendret. Filteret får strukturerte emneord
og kan miste gyldige omskrivinger. Det gir ingen garanti for kildebelegg.

## Lokal kjøring

Bruk miljøet beskrevet i MICRO73.md. Fra denne katalogen kjøres

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:/tmp
    python -B -m unittest
    python -B hybrid90.py /tmp/frozen
    python -B challenge91.py /tmp/frozen
    python -B reviewed90.py /sti/til/History-Go /sti/til/review.json /tmp/frozen

Den siste kommandoen tar samme kontrollfil som train_places.py.
Hele utvalget må være godkjent. Revisjon, kildefil, spørsmålspar og
adskilte trenings- og testdata kontrolleres før modellen leses.
Denne separate ja/nei-prøven bruker bare de to aktuelle klassene.
Resultatet viser summer uten utdrag. Positiv kjøring er enhetstestet
med konstruerte data. Ingen History Go-tekster inngår i tallene over.
