# Academy 14.2 – lærer en liten modell å kjenne igjen motstrid?

Kjør fra experiments/insight-bridge med Node 22.

```sh
node academy-teacher-142.cjs > /tmp/academy-142.json
node --test academy-memory.test.cjs academy-teacher-142.test.cjs
```

Filen academy-142.json i Git inneholder vekter og forvekslingsmatriser. Radene viser lærerens klasse, kolonnene modellens svar, begge i rekkefølgen i labels. Testene sammenligner både ny trening og lagrede vekter med matrisene. En regresjonstest dokumenterer en kjent feil i dette bestemte sjekkpunktet.

Læreren får ferdig annoterte hendelser og utsagnstyper gjennom review. Eleven får bare manuelt valgte trekk fra de to setningene. Begge nettverk har 12 skjulte tanh-enheter, fire utganger og 40 epoker med klassevektet kryssentropi og frø 142. Utvidet variant endrer både trekk og treningsmaler. Forsøket isolerer derfor ikke effekten av datamengde.

| Utvalg | Grunnmodell | Utvidet |
|---|---:|---:|
| Egne treningspar | 1520/1520 | 5824/6240 |
| new | 128/180 | 112/180 |
| free | 8/180 | 176/180 |
| blind | 20/180 | 40/180 |

Alle prøvene bruker kinoen og klubben, brannalarmen og oppussingen. Disse er holdt utenfor treningen. Hver prøve har 90 par i begge rekkefølger fra én gruppe setningsmaler. De er avhengige observasjoner. Resultatene er nå kjent, også for blind. Bruk nye uavhengige eksempler ved neste evaluering.

Å alltid svare «usikkert» gir 120/180 i hver prøve. I siste prøve overser den utvidede modellen alle 16 konflikter og alle 120 usikre par. «Det er feil at» mangler blant signalene. Fellesord som «stengingen» kan feiltolkes som samme hendelse. Samsvar viser bare forenlig polaritet.

Dette er et isolert forsøk på syntetiske par. Ingen personlige samtaler, endringer i lagret hukommelse, språkmodellvekter eller produksjonssvar. Behold regelmotoren som beslutningsgrunnlag.
