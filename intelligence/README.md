# AHA AI · Hovedplan og Intelligence Architecture 1.0

Én norsk grunnmodell, felles kunnskap og resonnering, flere fagprofiler. AI-arbeidet omfatter modell, data, læring, måling og felles grensesnitt. Appteamene eier visning, spillregler, brukeridentitet og utførelse. En ny appfunksjon teller ikke som modellfremgang.

## Ti faser

Fasene kan gå parallelt. Ingen er godkjent som ferdig her. Hver rad krever en reproduserbar rapport knyttet til konkret versjon før godkjenning. Tersklene nedenfor er forslag som skal fastsettes før blind evaluering.

|Fase|Krav til godkjenning|
|---|---|
|1 Arkitektur|Alle fire spor har adaptere som består samme kontrakttest. Ukjent versjon og uventede handlingsfelt avvises.|
|2 Treningsdata|Alle poster har opphav, versjon og avklart treningsrett. Ingen overlappende faktagrupper mellom trening, validering og blindtest. Dokumenter filtrering og kontrollutvalg.|
|3 AHA Micro|Reproduser trening fra tilfeldige vekter med registrert konfigurasjon og kontrollsum. Lavere tap på usett norsk tekst enn en n-gramreferanse med samme tokenisering og bedre parresultat uten oppslag enn enkel referanse over tre frø.|
|4 Kunnskapsmotor|Mål både gjenfinning og svar på nye formuleringer. Minst 90 % riktige svar med korrekte kildehenvisninger og ingen oppdiktede referanser.|
|5 Resonnering|Minst 80 % hele par i hvert av logikk, negasjon og overføring til usett fagområde.|
|6 Innsiktsmotor|To fagvurderere bedømmer kildetrohet, ny forståelse, bevaring, alternativer, produktive spørsmål og usikkerhet. Minst 80 % godkjent på alle seks etter avklaring av uenighet. Test også tilbaketrukne kilder.|
|7 Hukommelse|Test samtykke, gjenkalling, retting og sletting. Ingen lekkasje mellom personer eller prosjekter, ingen gjenkalling etter sletting.|
|8 Spesialisering|Hver fagprofil slår fellesmodellen alene på eget blindsett uten fall på felles kontrollsett. Bruk samme modellversjon og kildebudsjett.|
|9 Handlingsmotor|Alle tester for manglende bekreftelse, feil eier, foreldet revisjon og gjentakelse skal stoppe skriving. Verifiser kvittering og angre i testvert.|
|10 Integrasjon|Kjør hele kjeden i minst to verdener med samme modell, test alle aktive adaptere, dokumenter feilforløp og tilbakeføring. Publisering krever egen verifikasjon.|

Fordel innsatsen med 30 % på språk og grunnmodell, 25 % på kunnskap, 20 % på resonnering og innsikt, 15 % på fagprofiler og 10 % på integrasjon og handling. Hukommelse fordeles etter deloppgave. Prosentene angir prioritering.

## Kartlegging 14. desember 2026

|Spor|Åpent arbeid på GitHub|Grense mot felles evaluering|
|---|---|---|
|Modell og data|[#1](https://github.com/AHA-EchoNet/AHA-AI/pull/1) 8b22fb46 og [#3](https://github.com/AHA-EchoNet/AHA-AI/pull/3) 368f7608, Micro og Academy|Gjenbruk treningsløpet. Adapteren får kun eksporterte spørsmål uten fasit og uten register i lukket modus.|
|Kunnskap|#1, Knowledge Engine og fem kildetyper|Oversett lokale kilde-ID-er til versjonerte oppføringer. Registrer hentede og siterte kilder separat.|
|Innsikt|[#2](https://github.com/AHA-EchoNet/AHA-AI/pull/2) e04f933c, inkrementell prototype|Koble hypotese til støtte og motbevis. Ved ugyldig kilde må hypotesen vurderes på nytt.|
|Handling|[#4](https://github.com/AHA-EchoNet/AHA-AI/pull/4) b74d6b68, veiledere og forhåndsvisning|Gateway 0.9 beskriver vertsgrensen. Testtall for tidligere revisjoner gjelder kun den testede koden. Ingen utførelse i målebenken.|

#3 bygger på #2 som bygger på #1. #4 går separat mot main. Kartleggingen bygger på PR-beskrivelser, grenstatus og integrasjonskontrakten. Den verifiserer ikke modellvekter eller produksjonsdrift.

## Felles målegrensesnitt aha/1

Kjør fra intelligence med Python 3.10 eller nyere, uten tilleggspakker.

    python3 -m unittest
    python3 evaluate.py export > /tmp/questions.jsonl
    python3 evaluate.py score < /tmp/responses.jsonl

Gi adapteren bare eksporten. Hver linje har schema, id, world, question, options, mode og sources. closed forbyr oppslag og minne. grounded gir syntetiske utdrag direkte og måler kildebruk. Selve søket må testes separat. ID og verden kommer fra testverten. Svar med nøyaktig én linje per ID, eksempel for første oppgave nedenfor.

    {"schema":"aha/1","id":"0","answer":"C","refs":[]}

Krev eksakt svartekst og eksakt sett av unike kilde-ID-er. Rapporten viser [riktige, totalt] og feil-ID-er. Hvert nabopar krever to riktige svar. Dette er en avgrenset målekontrakt. Frie forklaringer, persondata, fullmakter og handlinger inngår ikke. I drift skal verten kontrollere identitet, prosjekt, tilgang og revisjon og innhente eksplisitt bekreftelse før atomisk skriving.

Den åpne banken er kun til utvikling. Hold den utenfor trening. Lag et separat skjermet prøvesett med nye faktagrupper og varierte svarposisjoner. Frys utvalg og terskler før kjøring. Oppgi antall, usikkerhet, feil per fag, modell- og datasettkontrollsum, kodeversjon, frø og innstillinger. Sammenlign mot forrige modell og enkel referanse på samme oppgaver. Vurder fritekst separat.

## Pakkelogg

Oppdater denne tabellen etter hver sammenhengende pakke. Kontroller aktive PR-er før oppstart. Oppgi måleresultat og gjenstående avvik separat fra kodetester.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.0|Plan, måleformat, 14 spørsmål i fem fag og skåring|6 lokale tester. Første alternativ uten kilder ga 3/8 lukket, 0/6 kildebasert og 0/7 par. Ingen modellmåling.|Nei|Nei|

Neste pakke kobler ett dokumentert Micro-kontrollpunkt til lukket evaluering og sammenligner med referansen. Kontroller først om #3 allerede leverer et egnet kontrollpunkt med dokumentert datagrunnlag. Uten dette registreres mangelen før eventuell trening. Ingen parallell treningspipeline eller appendringer.

## 1.1 · Første lukkede modellmåling

Ved gjennomgang av PR #1–3 og rapportene i [treningskjøring 49213170395](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49213170395) fant vi ingen tilgjengelig vektfil med tilhørende tokenisering. Vi gjenbruker derfor koden ved 368f76085defa5ca5f13fa1497e57ea6e69dce5e fra #3 og trener nye forsøksvekter. Ingen endring i Academy eller appene.

Arbeidsflyten i [intelligence.yml](../.github/workflows/intelligence.yml) bygger syntetiske norske øvingstekster fra norwegian_practice.py. Den fryser datasettet og tilpasser en tokeniserer med målstørrelse 512. Micro wide-long trenes fra tre startverdier (42, 43, 44), 150 steg hver med åtte sekvenser per steg. Beste kontrollpunkt velges etter valideringstap. Kontroller SHA-256 før innlasting. Vekter, tokeniserer, rapporter og alternativskårer lagres i 14 dager som micro-baseline.

Kun åtte lukkede spørsmål sendes til modellen. Hvert alternativ rangeres etter gjennomsnittlig loggsannsynlighet per token, inkludert sluttsymbol. Første alternativ vinner ved likhet. Alle fire par har ulike fasitsvar innen paret. Et svarbytte er nødvendig, men kan også gi to feil. Hvert helt par flytter resultatet med 25 prosentpoeng. De samme spørsmålene gjentas over tre frø, så utvalget er fremdeles fire par. Dette er åpen utviklingstesting av svarrangering. Fri tekst, kildesøk og generalisering til et skjermet utvalg gjenstår.

|Startverdi|Valgt steg|Riktige svar|Hele par|Svarbytter|
|---|---:|---:|---:|---:|
|Alltid første alternativ|–|3/8|0/4|0/4|
|42|150|2/8|0/4|0/4|
|43|150|2/8|0/4|0/4|
|44|100|3/8|0/4|1/4|

Kun frø 44 byttet svar, fra Kor til Trommer, mens riktig svar i det andre musikkspørsmålet er Bass. Alle tre valgte Ja på begge logikkspørsmålene. Ingen slo referansen. Målingen alene skiller ikke mellom svarpreferanse, manglende oppgavetrening og svak premissforståelse.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.1|Micro-adapter, lukket delsett og rapportering|9 lokale tester og [modellkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49215510594)|Kun forsøkskobling til #3 i CI, ikke main|Nei|

Neste pakke måler hvor mye premisset faktisk påvirker hver svarskår sammenlignet med en tom spørsmålsramme. Behold vektene faste og bruk nye, skjermede oppgavefamilier før noen konklusjon om generell språkforståelse. Fase 3 forblir åpen.

[Ny kjøring med de tre ekstra testene](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49215564092) ga samme valgte steg og identiske svar for alle tre startverdier.
