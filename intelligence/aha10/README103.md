# AHA AI 10.3

Kjør fra intelligence/aha10 med Python, NumPy og Node 20 eller nyere.

    python -B build103.py AHA-AI-10.2.npz AHA-AI-10.3
    node smoke103.cjs AHA-AI-10.3.html
    python -B -m unittest discover

HTML-filen virker lokalt. NPZ inneholder de uendrede språkvektene, fire
lærte vekter for årssifre og årstallene i trenings- og testutvalgene.
Bygget gjentar tilpasningen deterministisk med frø 103.

Minste kvadraters metode tilpasser forskjellen mellom to skårer til
forskjellen mellom to årstall. Dette lærer plassverdiene. 150 år gir
11 175 treningspar. De 77 andre årene inkluderer alle tre åpningene.
I testen inngår 5 852 ordnede par med ulike år og 77 med like år.
Omvendte par er avhengige observasjoner. Node kontrollerer også hele
området 1800–2026, inkludert treningsdata, og simulerer feil i vektene.

Appen leser årene fra strukturerte poster, tolker sammenligningsspørsmål
med faste mønstre og bruker modellens rangering til å velge et bygg.
Vanlig aritmetikk kontrollerer svaret og beregner avstanden i kalenderår.
Åpningsdatoer innenfor året er ukjent. Sammenligningssvar bruker maler.
Oppfølgingsspørsmål om by og år går til språkmodellen fra 10.2.
Testen måler tallrangering og samtaleflyt i en simulert DOM.
Den måler ikke generell tekstforståelse.
