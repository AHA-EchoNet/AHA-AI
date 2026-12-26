# Academy 14.3 – lærte ordvektorer for sammenligning

Kjør fra experiments/insight-bridge med Node 22 eller nyere.

```sh
node academy-text-143.cjs > /tmp/academy-143.json
node --test academy-memory.test.cjs academy-*14*.test.cjs
```

Hvert av de 77 ordene i treningsordforrådet har to lærte vektorer med 12 tall, én når ordet finnes i begge setninger og én ellers. Ukjente ord bruker samme to reservevektorer. Sammenligningen skjer før oppslag. Seks prosent av oppslagene maskeres tilfeldig under trening. Nettet summerer vektorene med et konstantledd, bruker tanh og beregner fire klasseverdier med softmax. Identitetsmatrisen a gjenbruker beregningen fra 14.2. Treningen bruker 18 epoker, klassevekting og frø 143.

Treningsdata består av 6240 par fra 14.2 og 3480 nye syntetiske par med samme steder og hendelser. Innsiktsmotoren får ferdige merkelapper på utsagn og hendelser. Eleven får bare setningene. Kontrollmodellen bruker den samme arkitekturen på de 6240 gamle parene.

| Prøve | 14.2 utvidet | 14.3 kontroll | 14.3 utvidet |
|---|---:|---:|---:|
| new | 112/180 | 116/180 | 116/180 |
| free | 176/180 | 132/180 | 132/180 |
| blind | 40/180 | 60/180 | 128/180 |
| manual | 10/24 | 14/24 | 17/24 |

De tre gamle prøvene var kjent på forhånd. De inkluderer omvendte par og 120 usikre svar per prøve. Manual har 24 håndskrevne par med fasit satt før første kjøring, seks per klasse. De er laget i samme utviklingsarbeid og mangler ekstern validering. For fremtidige forsøk er også disse eksemplene kjent. Ett frø og et lite utvalg gir ingen sikker effektstørrelse.

I academy-143.json ligger de avrundede vektene, resultatene og kontrollens målinger. Radene er fasit, kolonnene prediksjoner i rekkefølgen samsvar, mulig konflikt, alternativ og usikkert. Bruk classify(model,x,y) med model fra filen. Feltet answer er klasseindeks. Verdiene i p er ukalibrerte.

Ordrekkefølge og gjentakelser går tapt. Modellen forveksler ofte felles beskrivelse av utfallet med felles årsak. Den klassifiserer for eksempel is og personellmangel som samsvar når begge forklarer at toget ble innstilt. Bare én av seks alternative forklaringer i manual ble riktig. Ingen integrasjon i produksjon eller endring av den generative språkmodellen.
