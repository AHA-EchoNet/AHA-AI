# Micro 7.3 – leser modellen retningen?

I hver oppdiktet situasjon er kun den oppgitte direkte forbindelsen gyldig.
«Regnet førte til flommen» og «Flommen førte til regnet» får begge
spørsmålene om de to mulige retningene. Hvert spørsmål har dermed ett ja
og ett nei. Ordene for hendelsene er adskilt mellom trening og test.

Kjør fra denne katalogen med NumPy, SciPy, modellfilene fra 7.2 og
aha_tokenizer.py fra 368f76085defa5ca5f13fa1497e57ea6e69dce5e i PYTHONPATH.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:$PYTHONPATH python causal73.py /tmp/frozen

Originalen sammenligner gjennomsnittlig loggsannsynlighet for svarene
inkludert EOS. Et separat lineært svarlag bruker siste skjulte vektor
før svaret, standardisert på treningssettet, med ridge-regresjon
(lambda 1, mål ±1). Ingen modellvekter endres. Ingen History Go-data inngår.

I results73.json teller flips svarbytter ved snudd påstand, both par
med begge svar riktige og complete grupper med alle fire riktige.
Kontrollen gjentar svaret på samme spørsmål uten påstanden og får
nødvendigvis 32/64. Svarlaget treffer 105–113 av 128 under trening og
29–31 av 64 på nye ord. Ingen komplette testgrupper av 16.
Forsøket gir ikke grunnlag for å ta svarlaget i bruk. Selv perfekt
resultat kunne skyldes ordrekkefølge alene. Videre forsøk bør skille
mellom ordrekkefølge og årsaksretning med aktive og passive formuleringer.
