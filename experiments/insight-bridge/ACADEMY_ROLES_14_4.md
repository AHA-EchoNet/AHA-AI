# Academy 14.4 – årsak og virkning i korte påstander

Kjør i experiments/insight-bridge med Node 22 eller nyere.

```sh
node academy-roles-144.cjs > /tmp/academy-144.json
node --test academy-memory.test.cjs academy-*14*.test.cjs
```

To lineære softmax-modeller velger hvert sitt ord eller en tom verdi. De lærer vekter for ord på seks relative posisjoner i et vindu rundt hvert kandidatord, med 20 epoker og frø 144. Et fast sammenligningssteg sjekker likhet mellom de valgte ordene. Reverse betyr at rollene byttes, uten å avgjøre sannhet eller logisk konflikt.

Bruk extract(model,tekst) for årsak og virkning og compare(model,x,y) for sammenligning. Model er feltet model i academy-144.json. Dette er en isolert forskningsmodul uten aktivering i chat, hukommelse eller generativ språkmodell. 14.3 brukes til måling av tidligere svar. Klassene er forskjellige, så totalene er ikke direkte sammenlignbare.

Treningen bruker 448 syntetiske påstander, inkludert fysisk usannsynlige kombinasjoner for å bryte koblingen mellom enkeltord og roller. Fem setninger fra HG og AHA sine README-filer er merket uten direkte årsakspar. Kildene med Git-blob-ID ligger i academy-sources-144.json. Ingen fagartikler eller brukersamtaler inngår. Hovedmodellen har dessuten 88 eksempler der den skal avstå, inkludert flerordsuttrykk utenfor formatet.

| Utviklingsprøve | Kontroll | Med 88 ekstra |
|---|---:|---:|
| Kjente mønstre med nye substantiv | 36/36 | 36/36 |
| Utvidet setning med kilde | 0/12 | 0/12 |
| Nye språkmønstre | 12/24 | 0/24 |
| Ønsket avståelse | 1/12 | 12/12 |

Alle 36 ubesvarte positive par i hovedmodellen telles som bom. Prøven har fire grupper substantiver og seks malpar, hvert med samsvar, alternativ og omvendte roller. Flere par deler setninger. Fem av de tolv kontrolltilfellene påvirket utviklingen av de ekstra treningsmalene. Tallene er diagnostiske og gir ingen uavhengig validering. Test nye mønstre, flerdelte uttrykk og autentiske fagtekster før integrasjon.
