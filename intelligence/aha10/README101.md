# AHA AI 10.1

Start fra den leverte 10.0-modellen eller multi/step1200.npz fra README.
Kjør hver kommando i en egen prosess med NumPy og Python 3.12.

    export OPENBLAS_NUM_THREADS=1
    python -B expand101.py multi/step1200.npz v101
    python -B assess101.py v101/step1500.npz
    python -B regression101.py multi/step1200.npz v101/step1500.npz
    python -B novel101.py v101/step1500.npz
    python -B build101.py v101/step1500.npz demo.html
    node smoke.cjs demo.html
    python -B -m unittest

Den nye ordlisten har 154 symboler inkludert kontrolltegn. Gamle indekser
beholdes. Nye rader og utgangskolonner starter med tilfeldige verdier.
Alle 1 288 320 parametere inngår i treningen i 1500 steg med 12 eksempler
per steg. Dette er 18 000 presentasjoner av syntetiske eksempler.
Valg av navn og emne i oppfølginger hjelpes av et lokalt programminne.
Nettverket genererer svaret fra siste spørsmål eller en kort, rekonstruert
spørsmålssekvens. Det har ingen varig hukommelse.

Resultatene gjelder kvantiserte vekter. I results101.json er 497 av 500
svar helt riktige ved tilbakeholdte navn–by- og navn–yrke-par, inkludert
207 av 207 oppfølginger. Nye svarord er en overlappende undergruppe.
regression101.json bruker samme 200 spørsmål på begge modellene, inkludert
en tidligere svak formulering eksplisitt lagt til i treningen. novel101.json
bruker fire andre spørsmålsmaler med 50 uttrekk hver. De deler ord,
profilstruktur og svarformat med treningen. Resultatene er ikke et mål
på fri norsk samtale. Node-kontrollen tester skriptet med simulert DOM.
