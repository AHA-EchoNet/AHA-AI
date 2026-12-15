# Micro 8.1 – stemmer påstanden med utdraget?

Bruk miljøet fra MICRO73.md.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:$PYTHONPATH python verify81.py /tmp/frozen

288 syntetiske par brukes til trening. 96 tester har andre temaer enn
treningssettet. 48 tester har i tillegg seks nye kildeformuleringer.
Temaene er hentet fra forsøket i 8.0. Hvert utdrag har to setninger,
hvorav én er fast bakgrunn. Påstanden veksler mellom positiv og negativ.
Mulighet og tidsrekkefølge gir utilstrekkelig grunnlag for begge.
Testen gjelder samsvar med utdraget, ikke sannheten i en virkelig rapport.

Separate normaliserte gjennomsnittsvektorer fra frosne modeller eller
tegntrigrammer sentreres med treningsdata før lengden normaliseres.
Kjerneregresjon med regularisering 0,01 bruker enten utdrag alene
eller begge tekstene med produktledd. Ingen grunnvekter endres.
Matrisene viser fasit per rad og svar per kolonne. pairs krever to
riktige svar på samme utdrag. decisive_pairs utelater usikre utdrag.

På de seks nye formuleringene klarte Micro 42 begge svar for 3 av 16
avgjørbare utdrag. Tegntrigrammer klarte 12 av 16, men identifiserte
ingen av de 16 enkeltpåstandene med utilstrekkelig belegg.
Begrenset variasjon og gjentatte maler gjør testen uegnet som anslag
for autentiske rapporter.
