# Micro 8.0 – hvordan presenteres en årsak?

Bruk miljøet fra MICRO73.md og kjør

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:/tmp python source80.py /tmp/frozen

Generatoren lager 240 syntetiske treningssetninger fra 12 hendelsespar
og 20 maler. Fire andre par fra arbeidsliv og økonomi brukes i to tester.
Den første gjenbruker malene (80 setninger). Den andre bruker ti nye
maler (40 setninger). Testene deler hendelsespar. De 40 setningene
representerer bare to nye formuleringer per klasse.

Klassene er direkte påstand, utsagn tillagt en person, usikker forklaring,
avvist årsak og påstand om dokumentasjon. Sistnevnte betyr at teksten
viser til belegg. Ingen påstander er kontrollert mot virkelige kilder.
Malene tildeler fasiten. Setninger med overlappende klasser er ikke
systematisk undersøkt.

Hver frosset modell gir en gjennomsnittsvektor over prefikset før svar.
Et separat lineært lag tilpasses med ridge-regresjon (0,01) på enhetsvektorer.
Samme metode brukes med tegntrigrammer fra treningssettet. Matrisene i
results80.json har fasit i rader og prediksjoner i kolonner i labels-rekkefølge.

På nye maler får variant 43 alle personutsagn og usikre forklaringer
riktig, men bare 2 av 8 i hver annen klasse. Variant 42 tolker 6 av 8
direkte påstander som dokumenterte. Tegntrigrammer er best samlet.
Ingen av resultatene gir grunnlag for å bruke klassene som faktasjekk.
Ingen grunnvekter er endret.
