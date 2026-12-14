# Micro 8.2 – negasjon og tidsrekkefølge

Bruk miljøet fra MICRO73.md.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:$PYTHONPATH python negate82.py /tmp/frozen

Samme 48 testeksempler som i novel fra 8.1, allerede kjent under
utviklingen. Den nye klassifikatoren bruker separate gjennomsnitt for
påstand og utdrag og produktet element for element. Sammenlign kun
variantene i denne kjøringen. 8.1 brukte en annen klassifikator.

Base trener svarlaget med 288 par. Expanded bruker 576, inkludert
tidsrekkefølge og samtidighet. Tuned justerer i tillegg en kopi av de
128 skalaparameterne i siste LayerNorm. Normaliserte aktiveringer før
skalering mellomlagres og standardiseres med treningsstatistikk.
Det konstante biasleddet faller bort ved sentrering. Delta er L2-avstand
fra opprinnelig skala. Numeriske differanser kontrollerer gradientene.
Ingen lagrede modellfiler endres.

Samlet 51, 57 og 57 treff av 144 vurderinger. Temporal måler om
«inntraff etter» anses som utilstrekkelig belegg, kun én formulering
med fire temaer og to påstander per tema. Treffene økte fra 11 til 20
av 24. Alle variantene fikk 3 av 48 avgjørbare par helt riktige.
Gevinsten kan ikke tilskrives skalajusteringen. Ingen modell tas i bruk.
