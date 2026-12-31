# AHA AI 10.2 – steder og åpningsår

Bruk Python 3.12 og NumPy 2.3.5. Start med NPZ-filen fra 10.1.
Hver kjøring starter AdamW og tilfeldig datagenerator på nytt. Andre
runde gjentar dermed de samme 19 200 presentasjonene. Modellen har
193 symboler og 1 300 800 parametere. Alle lag trenes.

    export OPENBLAS_NUM_THREADS=1
    python -B places102.py AHA-AI-10.1.npz first
    python -B places102.py first/step1600.npz second
    python -B assess102.py second/step1600.npz
    python -B swap102.py second/step1600.npz
    python -B build102.py second/step1600.npz demo.html
    node smoke102.cjs demo.html
    python -B -m unittest

Stedsnavnene kombineres med tilfeldige byer og årstall under trening.
Opplysningene i disse fiktive eksemplene skal aldri brukes som historisk
kilde. Under kjøring får modellen en tekst med to bygg. Det siste
bygningsnavnet fra spørsmålet markeres i teksten. Appen holder rede på
siste navn og tema og omformulerer oppfølginger. Nettverket lager svaret
ord for ord. En separat kontroll blokkerer svar som avviker fra tillatte
faktasetninger for det valgte bygget. Den kontrollerer ikke spørsmålets
betydning. Differansen mellom åpningsår beregnes i JavaScript.

Kildene i history102.js gjelder Operahuset i Oslo, Grieghallen og
Nationaltheatret. Tilfeldige treningskombinasjoner kan ved en tilfeldighet
sammenfalle med ekte fakta. Ingen History Go-tekst er brukt.

first102.json og results102.json er henholdsvis første og andre runde.
Begge testes med samme generator og utelatte kombinasjoner av sted og
by eller år. Modellens kvantiserte svar må være helt riktige før filteret.
Tilsvarende må begge svar være riktige før og etter et bytte i
firstswap102.json og swap102.json. Byttetesten bruker ikke et separat
ordforråd. Resultatene gjelder begrensede tekstmaler.
Node-testen kjører den eksporterte appen med en enkel DOM-erstatning.
