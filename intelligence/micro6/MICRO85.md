# Micro 8.4 og 8.5 – hvor mye hjelper nye treningsavsnitt?

## 8.4 – justering av to deler av grunnmodellen

Vi bruker samme 576 syntetiske treningsoppgaver og 144 malbaserte
testoppgaver som i 8.3. I tillegg kommer 18 nye, håndskrevne og fiktive
avsnitt med 36 påstander. Hvert avsnitt vurderes to ganger, med og uten
«ikke» i påstanden. En tredel gir utilstrekkelig belegg i begge retninger.

Alle tre varianter begynner med 300 steg på svarlaget fra 8.3 og trener
20 steg til. Head fortsetter med svarlaget. Joint justerer også 128
biasverdier i siste utgangsprojeksjon i transformatorens siste
fremoverkoblete nettverk og 128 skalaverdier i siste LayerNorm.
Cautious dobler i tillegg vekten av eksempler uten tilstrekkelig belegg
i de siste 20 stegene. Endringene skjer på kopier i minnet.

Aktiveringer før siste normalisering mellomlagres. En endring i siste
bias gir et additivt ledd som er likt for alle tokenposisjoner. Etter
normalisering brukes treningssettets opprinnelige sentrering og
standardavvik og forholdet mellom ny og gammel skala. Ingen andre
transformatorvekter oppdateres. Testene kontrollerer de deriverte numerisk.

| Variant | Maler av 432 | Håndskrevet av 108 | Ukjent på håndskrevet |
|---|---:|---:|---:|
| Head | 200 | 36 | 77 |
| Joint | 201 | 36 | 77 |
| Cautious | 201 | 36 | 77 |

Tre modeller vurderer samme oppgaver. Metodene treffer begge påstander
i bare 5 av 36 avgjørbare par på håndskrevet tekst. De ekstra
parameteroppdateringene gir ingen målbar gevinst på disse avsnittene.

## 8.5 – endret treningsgrunnlag

Svarlaget fra 8.3 trenes fra samme startpunkt i 300 steg. Grunnmodellene
er frosne. 24 nye håndskrevne avsnitt brukes til trening og ytterligere 18
til test. De 18 fra 8.4 brukes ikke i denne sammenligningen.

| Treningssett | Oppgaver | Micro av 108 | Ukjent av 108 | Begge riktige av 36 avgjørbare par |
|---|---:|---:|---:|---:|
| Maler | 576 | 31 | 83 | 2 |
| Blandet | 624 | 30 | 70 | 2 |
| Håndskrevet | 48 | 44 | 31 | 7 |

Færre avståelser gir flere riktige svar totalt, men også flere sikre
feil på uklare avsnitt. På slike oppgaver falt riktig avståelse fra
26 til 14 av 36. Den enkle referansen med tegntrigrammer på håndskrevet
trening fikk 29 av 36 riktige på én kjøring uten modellvariasjon.

## Etterkontroll med ett utelatt tema om gangen

Vi samler de 60 håndskrevne avsnittene og trener på 19 av 20 temaer
i hver runde. De to påstandene og alle tre avsnittene fra samme tema
holdes samlet. Hver oppgave vurderes én gang per metode. Denne analysen
ble valgt etter resultatene over og er ikke en ny blindtest.

| Metode | Riktig av 120 | Avgjørbare par med begge riktige av 40 |
|---|---:|---:|
| Tegntrigrammer fra begge tekster | 88 | 28 |
| Bare utdrag | 65 | 0 |
| Bare påstand | 38 | 6 |
| Lengder og antall punktum | 52 | 8 |
| Micro 42 | 44 | 9 |
| Micro 43 | 59 | 3 |
| Micro 44 | 40 | 4 |

Påstandsmalen er fast. Resultatene kan være påvirket av skrivestil
og ordvalg. Alle avsnittene er laget for forsøket. Ingen historiske
påstander er verifisert. Vi anbefaler en separat test med flere
påstandsformer og ulike forfattere før man velger modell.

## Reproduksjon

Bruk NumPy, SciPy, de tre modellfilene fra 7.2 og aha_tokenizer.py
som i MICRO73.md. Fra denne katalogen med tokeniseringen i /tmp kjøres

    export OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:/tmp
    python -B adapt84.py /tmp/frozen
    python -B transfer85.py /tmp/frozen
    python -B audit85.py /tmp/frozen
    python -B -m unittest

Resultatene ligger i results84.json, results85.json og audit85.json.
Matrisene har fasit per rad og svar per kolonne i rekkefølgen støtte,
motsigelse og utilstrekkelig belegg. Ingen modellfiler overskrives.
