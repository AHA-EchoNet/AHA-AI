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

## 1.2 · Følsomhet for premisser

Vi låser de tre vektene fra kjøring 49215564092 og kontrollerer SHA-256 og tilhørende tokeniserer før bruk. Kildearkivet med vektene utløper 28. desember 2026. Arbeidsflyten premise.yml bruker samme kode fra #3 og trener aldri. Den åpne diagnosen omfatter 48 par, fordelt på 16 per tema. Åtte navnevalg og to spørsmålsretninger gjenbruker mønstre. Hvert par krever ett Ja og ett Nei. Oppgavene ble laget etter treningen og er holdt utenfor den. Malene er synlige i kodebasen.

Skåren er gjennomsnittlig loggsannsynlighet for Ja minus tilsvarende for Nei, inkludert sluttsymbol. Et positivt tall favoriserer Ja. Vi sammenligner med tomt spørsmålsfelt og med spørsmålet alene. Et par går i riktig retning dersom Ja-skåren er høyere for Ja-fasiten enn for Nei-fasiten, selv om begge svarene havner på samme side av null. Et helt riktig par krever at begge valgene er riktige. Lik skår teller ikke som treff. Små skårforskjeller kan skyldes ordlengde og tokenisering. Vi behandler ikke gjentatte maler som uavhengige observasjoner.

|Frø|Riktig av 96|Hele par av 48|Bytter|Riktig retning|Samme som tomt felt|Samme som kun spørsmål|
|---|---:|---:|---:|---:|---:|---:|
|42|45|6|15|21|29|57|
|43|48|0|0|26|96|96|
|44|48|0|0|23|96|96|

Frø 43 og 44 svarte alltid Ja. Frø 42 klarte 4/16 tidspar, 2/16 negasjonspar og 0/16 mengdepar. Ni par hadde begge svar feil. Ingen variant slår 48/96 ved fast svar. Resultatet dokumenterer ingen pålitelig premissforståelse. Ulike oppgaver og svaralternativer gjør at tallene ikke måler endring fra 1.1.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.2|Premissmåling med to kontroller|12 kodetester og [tre frosne modeller](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49216274211)|Kun CI i PR #5|Nei|

[Reserve 1.2](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49216433620) inneholder 120 nye par med andre formuleringer, 40 per tema. Spørsmål og fasit er separate artefakter med 90 dagers forespurt oppbevaring. Ingen modell har fått disse oppgavene i denne pakken. Malene er synlige, og personer med tilgang til kjøringen kan laste ned begge filer. Dette er et treningsskille uten egen tilgangskontroll for fasiten. Bruk den konkrete kjøringen fordi ny generering trekker andre eksempler.

- questions.jsonl SHA-256 21db15bf05c53602c207ef941d2da8708ef71ff9023dee39381fc505397c3ce5
- key.jsonl SHA-256 8240be6e7f5aebded8943589815ee6ddfc10e7af871c7bc13b574efe1a4f685b

Neste pakke sammenligner rå skår med skår korrigert for svarpreferanse på de åpne parene. Frys metode og målekriterier før reserven brukes. Skill bedret rangering fra endring i modellvekter.

## 1.3 · Svarpreferanser

[Reproduserbar sammenligning](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49216846732) av lagrede skårer fra 1.2. Samme spørsmål, tokenisering og vekter i alle tre varianter. Ingen trening eller bruk av reserve 1.2. Vi sammenligner rå Ja-minus-Nei-skår med to korreksjoner. Vi trekker fra enten tom skår eller skåren for spørsmålet uten premiss. Positiv rest gir Ja. Negativ rest gir Nei. Null gir ingen treff. Ingen likheter oppstod.

|Frø|Metode|Riktige av 96|Hele par av 48|Begge retninger av 24|Vunnet / tapt mot rå|
|---|---|---:|---:|---:|---:|
|42|Rå|45|6|1|0 / 0|
|42|Tomt felt|41|2|0|3 / 7|
|42|Spørsmål alene|41|3|0|11 / 15|
|43|Rå|48|0|0|0 / 0|
|43|Tomt felt|48|0|0|0 / 0|
|43|Spørsmål alene|43|0|0|9 / 14|
|44|Rå|48|0|0|0 / 0|
|44|Tomt felt|48|5|0|42 / 42|
|44|Spørsmål alene|53|7|0|26 / 21|

Begge retninger krever fire riktige svar på de samme to premissene med motsatt spørsmålsretning. De sju hele parene for frø 44 med spørsmålskorreksjon fordeler seg på fire tidspar, ett negasjonspar og to mengdepar. Ingen holdt i begge retninger. Samlet gikk enkelttreff fra 141 til 137 av 288 for begge korreksjoner. De 288 svarene gjelder 96 gjentatte spørsmål. Å flytte terskelen likt innen et par kan aldri snu rekkefølgen på de to skårene. Korreksjonene gir derfor ikke belegg for bedre semantisk forståelse.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.3|To terskelkorreksjoner, kontroll i begge retninger og feilbytter|16 kodetester og ni sammenligninger i CI|Kun PR #5|Nei|

Behold rå skår som referanse. Neste pakke skal først kartlegge relasjonstreningen i #3. Gjenbruk eksisterende trening med balanserte Ja/Nei-eksempler og motsatte spørsmål i adskilte familier. Sammenlign før og etter med likt treningsbudsjett og alle tre frø. Hold reserven utenfor metodevalg. Fase 3 og 5 står åpne.

## 1.4 · Lærer Micro av kontraster?

Academy ved 368f7608 har en relasjonsbank med oppdiktede begreper, en regelkontroll og en egen kandidatmodell. Studien kjører bankens audit og gjenbruker Micro, tokenisering og kontrollpunkter fra 1.1. Det er Micro som får oppdatert alle vekter. Regelkontrollen leverer ingen svar til Micro.

Hvert frø starter to ganger fra samme verifiserte kontrollpunkt. Vi bruker 180 steg med 12 spørsmål, AdamW med læringsrate 0,0003 og gradientklipping ved 1. Kontrollforsøket stokker fasiten innen hver identiske minibatch. Begge lærer ved kryssentropi over gjennomsnittlig loggsannsynlighet for Ja og Nei inkludert sluttsymbol. Vi bruker siste steg uten å velge modell etter testresultater. Treningsbanken har 544 spørsmål, 272 av hver svarverdi. Tidsrekkefølge har 32 spørsmål, negasjon og mengdeord har 256 hver. Ulik temavekt begrenser sammenligning på tvers av tema.

Arbeidsflyten henter reserve 1.2 etter begge treningene og sjekker filenes SHA-256. Fasit leses først etter alle svar per frø. Ingen identiske spørsmål tillates mellom settene. Åpent sett bruker kjente setningsmønstre med andre navn. Reserven bruker nye formuleringer, blant annet tidskjeder med tre personer. Den måler både nye formuleringer og endret vanskelighetsgrad. Den er nå brukt og skal ikke omtales som en ny blindtest ved senere justeringer.

[Treningskjøring 49217220889](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49217220889) lagret vekter for begge forsøk, tokeniserer og svar per frø. Tallene i de to siste kolonnene er riktige enkeltsvar / hele par.

|Frø|Forsøk|Øving av 544|Åpent av 96 / 48|Reserve av 240 / 120|
|---|---|---:|---:|---:|
|42|Før|260|45 / 6|127 / 15|
|42|Stokket|273|48 / 0|120 / 0|
|42|Trent|529|65 / 18|144 / 28|
|43|Før|272|48 / 0|120 / 0|
|43|Stokket|272|48 / 0|120 / 0|
|43|Trent|515|57 / 15|131 / 30|
|44|Før|272|48 / 0|120 / 0|
|44|Stokket|272|48 / 0|120 / 0|
|44|Trent|524|58 / 14|111 / 16|

På reserven økte summen fra 367 til 386 av 720 svar (+2,64 prosentpoeng). Stokket kontroll ga 360. Hele par økte fra 15 til 74 av 360. Samme 240 spørsmål brukes tre ganger. En uavhengig rettferdig mynt ville i forventning løst 90 av 360 par. En fast svarpreferanse gir null par. Parøkningen alene er derfor svakt belegg for forståelse.

|Reserve etter trening|42|43|44|Samlet før → etter|
|---|---:|---:|---:|---:|
|Tid|42|43|40|122 → 125|
|Negasjon|41|42|40|123 → 123|
|Mengde|61|46|31|122 → 138|

Øvingsresultatet på 96,1 % står mot 62,5 % på åpne spørsmål og 53,6 % på reserven. Mengdeord står for 16 av 19 ekstra treff, med tilbakegang for frø 44. Resultatene gir ikke grunnlag for å velge en produksjonsmodell.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.4|Kontrollert finjustering og overføringsmåling|19 kodetester, tre startpunkter, seks treningsløp|Kun CI i PR #5|Nei|

Neste pakke bør balansere antall øvelser per tema og variere ordstilling, navn og setningslengde hver for seg. Mål både korrekt og omvendt svarbytte. Bruk en ny holdt-av familie til sluttkontroll. Fasene 3 og 5 er fortsatt åpne.

## 1.5 · Overføring til nye formuleringer

[Trening og sammenligning](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49218449086) bruker de tre startpunktene fra 1.1 og tilsvarende ferdigtrente vekter fra 1.4. Variert trening starter på nytt fra 1.1. Begge treningsopplegg bruker 180 steg à 12 med samme læringsrate og tapsfunksjon. I 1.5 får hvert tema fire plasser per steg, fordelt på to motsatte premisser og to spørsmålsretninger. Det gir 720 visninger per tema. Banken har 384 oppføringer og 368 unike spørsmål. Gjentakelser har samme fasit. Vi varierer tidsuttrykk, ordstilling og tekstlengde. Forsøket endrer også sammensetningen av minibatcher og kan ikke isolere effekten av hvert grep.

Ny syntetisk prøve med 160 spørsmål per tema, til sammen 240 par. Nye navn, verb og formuleringer. Malene er synlige i koden. Første prøve på disse formuleringene for alle tre varianter. Dette er ikke en uavhengig ekstern språkprøve. Sammenlign variantene innen denne prøven, ikke direkte med prosentene på reserven i 1.4.

|Variant|Frø 42|Frø 43|Frø 44|Tre kjøringer|Begge riktig / begge feil av 720 par|
|---|---:|---:|---:|---:|---:|
|Start|243|240|240|723/1440|6 / 3|
|1.4|242|230|230|702/1440|37 / 55|
|1.5|303|296|293|892/1440|255 / 83|

|Tema|1.4 av 480|1.5 av 480|
|---|---:|---:|
|Tid|238|234|
|Negasjon|238|382|
|Mengde|226|276|

Samme spørsmål gjentas for tre frø. Negasjon står for 144 av 190 ekstra treff. Andelen hele par øker, men også antallet par med to feil. For tid gir 1.5 bare 22 helt riktige mot 28 helt feil. Ingen generell godkjenning av resonnering. Neste forsøk bør isolere tidsrekkefølge med bytte av aktør, før/etter og omvendt spørsmål som separate kontroller. Behold de andre temaene som regresjonsprøver.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.5|Balansert trening og felles overføringsprøve|22 kodetester og tre vellykkede jobber|Kun CI i PR #5|Nei|

## 1.6 · Rekkefølge og bevaring

[Treningskjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49219195759) starter fra de tre variantene i 1.5. Alle treff og feil på den tidligere prøven må gjenskapes før trening. Hvert av 180 steg inneholder åtte rekkefølgeoppgaver og fire tidligere øvelser på negasjon og mengde. AdamW med læringsrate 0,0001. Samme tokenisering og rå svarskår som i 1.5.

Den nye prøven har 120 spørsmål per type. Hver situasjon har to premisser og to spørsmålsretninger, slik at alle fire kombinasjoner må besvares riktig for full uttelling. Navnene er nye i forhold til rekkefølgetreningen. Setningsmalene er kjent. De to kjedene bruker tre personer, med ankomst før og løping etter som hendelser. Prøven fra 1.5 kontrollerer overføring til en annen formulering og bevaring av de to øvrige temaene.

|Ny prøve, tre frø|1.5|1.6|
|---|---:|---:|
|Før eller etter, av 360|177|176|
|Først og sist, av 360|176|176|
|Kjede med før, av 360|202|189|
|Kjede med etter, av 360|176|183|
|Alle svar, av 1440|731|724|
|Alle fire riktige, av 360 situasjoner|32|23|

På 1.5-prøven gikk tid fra 234 til 239, negasjon fra 382 til 379 og mengdeord fra 276 til 269 av 480 per tema over tre frø. Totalt 892 til 887. På den nye prøven endret frø 42 seg fra 228 til 238, 43 fra 250 til 254 og 44 fra 253 til 232 av 480. Variasjonen gir ikke grunnlag for å hevde systematisk fremgang eller tilbakegang.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.6|Videre trening på rekkefølge med repetisjon|24 kodetester og tre fullførte treningsjobber|Kun CI i PR #5|Nei|

Behold 1.5 som referanse. Neste forsøk bør isolere aktørbytte fra bytte av relasjonsord og kontrollere om vektene kan lære et lite fast sett før videre skalering. Hold samme spørsmål og treningsbudsjett i kontrollgruppen. Fase 5 fortsatt åpen.

## 1.7 · Kan Micro lære et lite fast sett?

[Diagnosekjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49219690810) sammenligner to læringsrater fra de samme tre kontrollpunktene i 1.5. Hvert forsøk bruker 200 steg med 16 spørsmål per steg, AdamW og samme tilfeldige utvalg per frø. Vi lagrer treff per spørsmål. Ingen nye vekter velges til drift.

32 spørsmål til trening, 32 med kjente navn i nye par og 64 med andre navn. De 128 tekstene er unike. Nye navn gjelder denne finjusteringen. Malene er de samme. Hvert navnepar gir fire oppgaver om identitet, fire om hvem som hjalp hvem og åtte om tid. For tid varieres personrekkefølgen i premiss og spørsmål samt før/etter i premisset uavhengig. En komplett tidsserie krever åtte riktige. Høy treningsskår alene dokumenterer bare tilpasning til det lille settet. Arkitekturen holdes fast, så forsøket kan ikke avgjøre hvilken modellstørrelse som er best.

|Læringsrate|Trening av 96|Nye par av 96|Nye navn av 192|Hele tidsserier med nye navn av 12|
|---|---:|---:|---:|---:|
|Før|50|46|86|0|
|0,0001|96|74|88|0|
|0,0005|96|79|96|0|

Samme oppgaver gjentas over tre frø. Ved 0,0005 ga nye par 20/24 på identitet, 24/24 på aktør og 35/48 på tid. Nye navn ga 21/48, 23/48 og 52/96. Bare én av seks tidsserier med nye par ble helt riktig ved denne raten. Begge rater løste alle tidsseriene i treningssettet. Micro har tilstrekkelig kapasitet til å tilpasse seg disse 32 spørsmålene. Studien viser ikke robust overføring til nye navn og isolerer ikke betydningen av tokenisering, treningsbredde eller modellstørrelse.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.7|Kontrollert navnebytte og to læringsrater|26 kodetester, tre jobber og seks finjusteringer|Kun CI i PR #5|Nei|

Neste forsøk bør variere antall navn i treningen ved fast antall steg og skille navn med lik og ulik tokenlengde. Bruk et nytt navneutvalg til sluttmåling. Behold 1.5 som referanse.

## 1.8 · Navnevariasjon og tokenlengde

[Kjøring 49220163199](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49220163199) starter fra Micro 1.5. Vi trekker to forskjellige navn fra fire eller 32 mulige per steg. Begge opplegg gir 200 steg med de samme 16 oppgavetypene og læringsrate 0,0005. Antallet forskjellige navnepar og repetisjoner per navn varierer med utvalget. Tallene er ikke direkte sammenlignbare med 1.7 som brukte faste par.

Testnavnene er utenfor begge finjusteringssettene. Vi måler antall tokens for hvert navn med innledende mellomrom. De samme navnene kombineres først i par med lik lengde og så i par med ulik lengde. Dette er en beskrivende sammenligning. Endrede par kan påvirke resultatet. Identitet, aktør og tid gir henholdsvis fire, fire og åtte spørsmål per par. Verbprøven bruker begge pargrupper og bytter hjalp til ringte og kom til startet. Den utelater identitet. Ingen modelldrift eller endring av appene.

|Treningsutvalg|Lik lengde /576|Ulik lengde /576|Samlet /1152|Nye verb /864|
|---|---:|---:|---:|---:|
|Start|290|297|587|427|
|4 navn|332|261|593|435|
|32 navn|321|300|621|440|

|Treningsutvalg|Identitet /288|Aktør /288|Tid /576|
|---|---:|---:|---:|
|Start|142|140|305|
|4 navn|138|155|300|
|32 navn|146|128|347|

24 testnavn inngår i 12 par per lengdegruppe. Samme prøve gjentas for tre frø. På tidsoppgaver med kjent verb steg antall treff fra 300 til 347 ved større navneutvalg. Med endrede verb gikk tid fra 295 til 293 av 576. Aktør med kjent verb falt fra 155 til 128. For ulik lengde ligger 32 navn bare tre treff over start. Dette påviser ikke generell rolleforståelse eller at tokenlengde er årsaken.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.8|Navnevariasjon, lengdegrupper og verbbytte|29 kodetester, tre jobber og seks finjusteringer|Kun CI i PR #5|Nei|

Behold 1.5 som referanse. Neste forsøk bør holde navnepar og antall steg fast og variere antall verb i treningen. Mål aktør og tid separat med nye verb og kontroller tidligere resultater på negasjon og mengde.

## 1.9 · Hvem gjorde hva med hvem?

[Rollekjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49220593216) starter fra tre 1.5-kontrollpunkter og sjekker gamle treff og feil før trening. Hvert frø får to forsøk på 200 steg med 16 spørsmål og læringsrate 0,0005. Begge bruker identiske navnepar fra 32 navn. Det første bruker bare hjalp, det andre roterer mellom åtte verb. Alle varianter testes med 16 separate navnepar. Testen med kjent verb bruker hjalp. De fire verbene reddet, vekket, inviterte og fant er utelatt fra denne finjusteringen. Tidligere eksponering i grunntreningen er ikke utelukket.

Per verb og navnepar varierer vi aktiv og passiv form, hvem som handler, hvem spørsmålet gjelder og om det spørres etter aktør eller den handlingen gjelder. En full serie krever alle 16 svar riktige. Spørsmålene er binære og balanserte. Prøven bruker kjente setningsmaler. Tallene summerer de samme oppgavene over tre frø.

|Trening|Kjent verb /768|Nye verb /3072|Aktør /1536|Den handlingen gjelder /1536|Aktiv /1536|Passiv /1536|Hele serier /192|
|---|---:|---:|---:|---:|---:|---:|---:|
|Start|377|1500|762|738|721|779|0|
|Ett verb|415|1520|771|749|775|745|0|
|Åtte verb|403|1566|775|791|783|783|0|

|Tidligere prøve|Tid /480|Negasjon /480|Mengde /480|Samlet /1440|
|---|---:|---:|---:|---:|
|Start|234|382|276|892|
|Ett verb|248|268|231|747|
|Åtte verb|240|205|246|691|

Åtte verb ga 46 flere treff enn ett verb på nye verb, men 51,0 % er nær tilfeldig valg og ingen hele serier ble løst. På negasjon falt åtteverbsvarianten for alle tre frø fra 138 til 61, 123 til 36 og 121 til 108 av 160. Ingen variant erstatter 1.5. Resultatet gjelder denne treningsplanen og viser ikke at verbvariasjon alene forårsaker tapet.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|1.9|Aktør og berørt person i aktiv og passiv form|32 kodetester, seks finjusteringer, tre vellykkede jobber|Kun CI i PR #5|Nei|

Neste forsøk bør måle bevaring underveis. Sammenlign ren rolletrening med innblanding av eldre treningsoppgaver ved samme stegbudsjett og læringsrate. Hold gamle testspørsmål utenfor treningen. Evaluer mot 1.5 og bruk nye verb til sluttkontroll.

## 2.0 · Bevaring ved videre trening

[Kontrollert forsøk](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49221743170) med tre 1.5-kontrollpunkter, to læringsrater og to treningsopplegg. Før trening må modellen gjenskape hele treffmønsteret på de gamle prøvene. Ren rolletrening bruker 16 rolleoppgaver per steg. Blandet trening erstatter åtte med eldre treningsoppgaver om tid, negasjon og mengde. Begge får 200 steg, samme navnepar og verbplan. Sammenligningen kan ikke skille effekten av repetisjon fra redusert mengde rolletrening.

Vi måler tidligere ferdigheter ved steg 0, 50, 100 og 200. Rolleprøven med filmet, intervjuet, valgte og så brukes bare ved start og slutt. Disse verbene er utenfor denne finjusteringen. Vi kontrollerer tekstoverlapp mellom treningsoppgaver og prøver. Hvert frø får samme 480 gamle og 1024 nye spørsmål. Den nye prøven er forskjellig fra 1.9. Den brukes ikke til valg av treningssteg.

Foreslått krav til videre utprøving fastlagt før kjøring i passes(): Maksimalt åtte tapte treff av 160 i hvert gammelt tema, minst 564 av 1024 på roller og gevinst på minst 31 rolletreff ved steg 200. Alle tre frø må klare dette. Ingen automatisk publisering.

|Opplegg|Tid /480|Negasjon /480|Mengde /480|Gamle samlet /1440|Roller /3072|Godkjente frø|
|---|---:|---:|---:|---:|---:|---:|
|Start|234|382|276|892|1551|–|
|Ren 0,0001|252|312|269|833|1541|0/3|
|Blandet 0,0001|239|344|259|842|1575|0/3|
|Ren 0,0005|240|205|246|691|1553|0/3|
|Blandet 0,0005|235|355|258|848|1534|0/3|

|Negasjon /480|Steg 0|50|100|200|
|---|---:|---:|---:|---:|
|Ren 0,0001|382|292|288|312|
|Blandet 0,0001|382|366|374|344|
|Ren 0,0005|382|239|231|205|
|Blandet 0,0005|382|382|352|355|

Blandet trening ved 0,0005 ga 150 flere treff på negasjon enn ren trening ved samme rate, men 27 færre enn start. Ved 0,0001 fikk blandet trening flest rolletreff, bare 24 over start. Endringen for frø 42, 43 og 44 var henholdsvis +28, −6 og +2. Ingen oppfylte kravene. Behold 1.5. Steg 100 har ingen rolleprøve og kan ikke godkjennes etterpå.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.0|Repetisjon og måling gjennom treningen|35 kodetester, tolv forsøk, tre fullførte jobber|Kun CI i PR #5|Nei|

Neste forsøk bør kontrollere for antall rolleoppgaver. Sammenlign åtte rolleoppgaver alene per steg med de samme åtte pluss repetisjon. Bruk egen valideringsprøve for stoppunkt og hold sluttprøven separat.

## 2.1 · Valg av kontrollpunkt

[Treningskjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49223327158) bruker samme åtte rolleoppgaver per steg i begge forsøk. Blandet trening legger til åtte eldre oppgaver. Begge har 200 steg og læringsrate 0,0001 fra Micro 1.5. Blandet trening behandler dobbelt så mange eksempler og halverer rolleoppgavenes andel i gjennomsnittstapet. Dette kontrollerer antall rolleoppgaver, men ikke samlet beregningsmengde eller relativ vekting.

Validering skjer ved steg 0, 50, 100, 150 og 200 på 640 spørsmål med egne navn og to egne rolleverb. Første tap på mer enn åtte av 160 per gammelt tema registreres. Blant tillatte steg velges flest rolletreff, deretter høyest sum på gamle tema og deretter tidligste steg. Startvektene kan vinne. Vi fullfører begge løp for å sammenligne mot fast sluttsteg. Valget låses før sluttprøven. Vektene lastes tilbake og valideringsresultatet kontrolleres.

Sluttprøven bruker de 480 tidligere regresjonsspørsmålene og 1024 rolleoppgaver med belønnet, fotograferte, klemte og passerte. Ingen tekstoverlapp mellom trening, validering og sluttprøve. Malene er beslektet. Kun rolleverbene er nye i denne sluttmålingen. Kravene fra 2.0 gjelder fortsatt.

|Opplegg|Tid /480|Negasjon /480|Mengde /480|Gamle /1440|Roller /3072|
|---|---:|---:|---:|---:|---:|
|Start|234|382|276|892|1554|
|Ren ved 200|246|226|245|717|1540|
|Ren valgt|234|382|276|892|1554|
|Blandet ved 200|239|344|259|842|1522|
|Blandet valgt|230|388|257|875|1536|

|Frø|Første varsel ren|Valgt ren|Første varsel blandet|Valgt blandet|
|---|---:|---:|---|---:|
|42|50|0|50|0|
|43|50|0|Ingen|200|
|44|50|0|100|50|

Ren trening ga varsel ved første kontroll for alle frø. Valg av startvekter forklarer hele bevaringen i den armen. Ved samme sluttsteg ga blandet trening 125 flere gamle treff enn ren trening og 18 færre rolletreff. Valideringsvalget for blandet trening ga 33 flere gamle og 14 flere rolletreff enn fast sluttsteg. Likevel tapte frø 44 tolv treff på mengde fra start i sluttprøven. Ingen valgte vekter oppfylte samlet krav. 1.5 forblir referanse.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.1|Valideringsvalg, varsel og kontrollert gjenlasting|38 kodetester, seks løp og tre vellykkede jobber|Kun CI i PR #5|Nei|

Neste forsøk bør teste om modellen klarer en enklere rolleoppgave med bare aktiv form før passiv legges til. Bruk ombytting av deltakerne som kontroll og behold valideringsvalget. Ingen ny produksjonsmodell er valgt.

## 2.2 · Aktiv og passiv form

[Treningskjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49224202839) sammenligner to løp fra hvert av tre 1.5-kontrollpunkter. Hvert steg har åtte rolleoppgaver og åtte tidligere treningsoppgaver. Læringsraten er 0,0001. Premissene er aktive i de første 100 stegene. Deretter fortsetter det ene løpet med aktive premisser. Det andre veksler mellom aktive og passive premisser i blokker, med 48 passive steg. Spørsmålene om den berørte personen har passiv form i begge løp. Forsøket isolerer dermed formen på premisset. Det måler ikke generell grammatikk eller eksplisitt ordklassemerking.

Valg av vekter følger 2.1. Sluttprøven måler 480 gamle oppgaver og 1024 rolleoppgaver i hver av to grupper med henholdsvis kjente og nye verb. Nye verb i denne finjusteringen er kysset, undersøkte, spurte og ansatte. Vi spør om både aktør og berørt person, med begge navn som svarforslag. Et byttepar krever riktig svar når de to personene bytter plass mens spørsmålet holdes fast. Begge setningsformer er med i sluttprøven. Samme tekster gjentas for tre frø.

|Ved fast steg|Gamle /1440|Kjente verb /3072|Nye verb /3072|Hele byttepar med nye verb /1536|
|---|---:|---:|---:|---:|
|Start|892|1519|1543|307|
|Aktiv 200|863|1521|1506|262|
|Aktiv så blandet 200|848|1558|1556|283|

På nye verb ga aktiv så blandet 805/1536 på aktør og 751/1536 på berørt person. Start ga 783 og 760. De 13 ekstra enkelttreffene sammenfalt med 24 færre hele byttepar. Ingen stabil forbedring. Alle seks valideringsvalg ble steg 0, og ingen sluttvariant oppfylte kravene i 2.0. Behold Micro 1.5.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.2|Aktive premisser og gradvis innføring av passiv|40 kodetester, seks løp, tre vellykkede jobber|Kun CI i PR #5|Nei|

Neste forsøk bør sammenligne direkte valg mellom to navn med Ja/Nei på de samme handlingene. Balanser rekkefølgen og kontroller navnepreferanse med tomt premiss. Mål hele byttepar før større trening.

## 2.3 · Navnevalg eller ja/nei?

[Diagnosekjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49225853261) bruker de tre frosne Micro 1.5-modellene. Hvert direkte spørsmål svarer til to ja/nei-spørsmål, ett per person. Samme verb, rolle, premiss og fasit som i 2.2. Identisk spørsmål stilles også etter at navnene byttes i premisset. Et helt par krever to riktige svar. Alternativene skåres separat med gjennomsnittlig loggsannsynlighet per token inkludert sluttsymbol. Lik skår gir ingen treff.

Vi måler også hvilken person modellen velger når bare spørsmålet står igjen. Korrigert navnevalg trekker denne skårforskjellen fra forskjellen med premiss. Den samme justeringen gjelder begge spørsmål i et byttepar og kan ikke snu deres innbyrdes rangering. Et likt valg med og uten premiss sier noe om svarpreferanse, men kan også skyldes tokenisering og selve spørsmålsformen. De samme 512 situasjonene per frø er brukt tidligere. Dette er en åpen diagnose uten ny trening.

|Metode|Enkelttreff|Hele byttepar|
|---|---:|---:|
|Ja/nei|1543/3072|307/1536|
|Direkte navn|755/1536|92/768|
|Korrigert navn|767/1536|88/768|

Ja/nei gjenskaper tallene fra start i 2.2. Begge ja/nei-svar om samme rolle var riktige i 252 av 1536 tilfeller. Direkte navn ga 364/768 for aktør og 391/768 for berørt person. I 1023 av 1536 tilfeller valgte modellen samme navn som uten premiss. Korrigering ga tolv ekstra enkelttreff og fire færre hele par. Ingen metode gir pålitelig rolleforståelse. Micro 1.5 beholdes.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.3|Direkte valg, navnepreferanse og kontroll av rollebytte|42 kodetester og tre vellykkede modellkjøringer etter korrigert importrekkefølge|Kun CI i PR #5|Nei|

Neste pakke bør teste om modellen klarer å hente ut første og siste navn i en enkel setning før vi prøver mer rolletrening. Bruk de samme navnene i begge posisjoner og kontroller for tokenlengde. Dette skiller problemer med navnegjengivelse fra problemer med grammatisk rolle.

## 2.4 · Direkte lesing av tre ord

[Diagnosekjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49226513724) bruker frosne vekter fra 1.5 og navnegruppene fra 1.8. Samme navn pares med lik og ulik tokenlengde. For første og siste navn bytter vi navnene i premisset. For gjenkjenning erstattes ett navn mens det andre holdes fast. Bare ett alternativ finnes i teksten. For midtordet skifter verbet mens navnene står fast. Hvert par krever at begge svar blir riktige. Vi sammenligner også valget med det samme spørsmålet uten setningen.

Dette er rangering mellom to oppgitte svar, ikke fri gjengivelse. Alternativene skåres hver for seg med gjennomsnittlig loggsannsynlighet per token inkludert sluttsymbol. Lik skår gir ingen treff. Et fast svar gir 50 % enkelttreff og ingen hele par. Uavhengig tilfeldig valg gir i forventning 25 % hele par. Samme prøve gjentas for tre frø.

|Oppgave|Treff /576|Hele par /288|Samme valg uten premiss /576|
|---|---:|---:|---:|
|Første navn|292|39|394|
|Siste navn|291|41|373|
|Navn i teksten|286|34|416|
|Ordet i midten|319|53|295|

Samlet 1188/2304 enkelttreff og 167/1152 hele par. Lik tokenlengde ga 604/1152 og 82/576 hele par, ulik lengde 584/1152 og 85/576. Forskjellen i enkelttreff gjenfinnes ikke i parresultatet. Selv uten grammatisk rolletolkning er svarene ustabile. Vi kan ikke skille manglende informasjonsuthenting fra svikt i spørsmålsforståelse eller svarrangering med dette forsøket alene.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.4|Navneposisjon, gjenkjenning og midtord|44 kodetester og tre fullførte modelljobber|Kun CI i PR #5|Nei|

Neste pakke bør sammenligne modellens eksisterende svarrangering med en enkel avlesning av ordposisjon fra frosne modellrepresentasjoner. Hold navn adskilt mellom trening og prøve, mål mot en tilfeldig initialisert modell og en enkel tekstregel. Rapporter eventuell gevinst i avleseren separat fra Micro.

## 2.5 · Hva kan leses ut fra siste skjulte tilstand?

[Diagnosekjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49228917058) bruker samme prøve som 2.4. For hvert frø sammenligner vi frosne 1.5-vekter med tilfeldig initialisert Micro med samme arkitektur og tokeniserer. Begge testes med vanlig svarrangering og en separat avleser. Ingen av grunnmodellene oppdateres.

Avleseren kombinerer siste skjulte tilstand etter spørsmålet med forskjellen mellom svaralternativenes gjennomsnittlige tokenvektorer. Vi sentrerer på treningsdata og bruker normaliserte vektorer og bilineær ryggregresjon med fast regularisering 0,1. Fire avlesere får oppgavetypen direkte. Hver får 256 merkede treningsrader. Navn er adskilt mellom avlesertrening og prøve, mens maler og fire verb gjenbrukes. Resultatet på midtord viser derfor ikke overføring til nye verb. En regel med tilgang til oppgavetype og treordsformat fungerer som kontroll av fasiten. Den er ikke en generell språkmodell.

|Grunnmodell og metode|Treff /2304|Hele par /1152|
|---|---:|---:|
|Micro 1.5 vanlig|1188|167|
|Tilfeldig vanlig|1180|84|
|Micro 1.5 med avleser|1583|492|
|Tilfeldig med avleser|1926|777|
|Tekstregel på treordsformat|2304|1152|

|Avleser, treff av 576|Micro 1.5|Tilfeldig|
|---|---:|---:|
|Første navn|342|461|
|Siste navn|343|473|
|Navn i teksten|396|440|
|Midtord|502|552|

Avleseren med tilfeldige grunnvekter slo avleseren med Micro i alle tre kjøringer. For frø 42, 43 og 44 var treffene 656 mot 532, 650 mot 509 og 620 mot 542 av 768. Den vanlige Micro-rangeringen gjenskapte 2.4. Målingen viser at den valgte avleseren kan utnytte informasjon i siste tilstand, men gevinsten kan ikke tilskrives språkmodelltreningen. Vi har ikke isolert effekten av inngangsvektorer, lag eller egenskaper ved avleseren. Ingen modell erstattes.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.5|Avlesere og kontroller for tilfeldig initialisering og enkel tekstregel|46 kodetester, tre fullførte jobber|Kun CI i PR #5|Nei|

Neste forsøk bør bruke samme svarvektorer for begge modellene og måle hvert lag ved slutten av setningen og etter spørsmålet. Inkluder et kontrollforsøk uten setning og nye verb som holdes utenfor avlesertreningen.

## 2.6 · Lagvis avlesning med felles svarvektorer

[Lagprøven](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49229586705) bruker samme frosne Micro 1.5 og tilfeldige arkitekturkontroll som 2.5. Begge får én felles tilfeldig tabell for svaralternativenes tokens, med frø 2026, uavhengig av grunnvektene. For hver oppgavetype, hvert lag og hver plassering trener vi en egen avleser med samme metode som i 2.5. Vi måler siste token etter setningen, etter hele spørsmålsrammen inkludert Svar, og etter samme ramme uten setning. Vi registrerer også utgangen etter sluttnormalisering.

Testen har 768 oppgaver med de opprinnelige verbene og 768 med malte, fotograferte, tegnet og intervjuet. De fire siste er nye for avleseren, men kan ha vært brukt i tidligere Micro-forsøk. Navn er adskilt mellom trening og test. Samme oppgaver gjentas over tre frø. Et helt par krever begge svar riktige. Kontroll uten premiss må gi identiske skårer innen paret. Ved helt lik skår for begge alternativer får ingen av dem treff. Kontrollens viktigste mål er antall hele par.

|Nye verb, treff av 2304|Micro setning|Micro full ramme|Tilfeldig setning|Tilfeldig full ramme|
|---|---:|---:|---:|---:|
|Lag 1|1214|1283|1354|1309|
|Lag 2|1272|1299|1560|1466|
|Lag 3|1243|1293|1599|1525|
|Lag 4|1259|1270|1618|1594|
|Sluttnormalisering|1294|1272|1616|1590|

|Full ramme etter normalisering|Kjente verb|Nye verb|Hele par nye /1152|Midtord kjent → nytt /576|
|---|---:|---:|---:|---:|
|Micro|1536|1272|271|493 → 293|
|Tilfeldig|1815|1590|477|551 → 337|

Ingen av de 20 aggregerte kontrollene uten setning løste et helt par. Micro hadde 22 færre enkelttreff med full ramme enn ved setningsslutt på nye verb, men 22 flere hele par. Dermed finnes ikke entydig støtte for at spørsmålet ødelegger informasjon. Forskjellen mellom modellene består med felles svarvektorer. Avleserne er selv trent og får oppgavetypen. Resultatene dokumenterer ikke bedre generell språkforståelse i en utrent modell. Ulike lag og siste token kan gjøre informasjon mer eller mindre tilgjengelig for akkurat denne metoden.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.6|Fire lag, sluttnormalisering og tre tekstbetingelser|48 kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

Behold 1.5. Neste forsøk bør sammenligne siste token med avlesning fra alle tekstposisjoner på separate verbsett. Kontroller mot en enkel ordliste uten kontekst og hold svarvektorene faste.

## 2.7 · Hele setningen og endret ordstilling

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49230013341) sammenligner siste token, gjennomsnitt av alle setningstokens og tre sammenkoblede gjennomsnitt fra påfølgende tredeler av tokenrekken. Tredelene følger ikke ordgrenser og gir tre ganger så mange egenskaper. Vi bruker sluttnormaliserte tilstander fra frosne modeller. Prefikset kodes separat og utelates fra gjennomsnittene. Siste posisjon beregnes på nytt i denne sammenligningen. Avleseren får oppgavetypen, uten å måtte forstå spørsmålet. Svarvektorer, regularisering og adskilte navnegrupper følger 2.6.

Vi varierer verb og setningsmønster hver for seg og sammen. Fra «Eva hjalp Per» til «I går hjalp Eva Per» endres både lengde og plassering. Verboppgaven ber om verbet også når det ikke står mellom navnene. Hver prøve har 768 spørsmål gjentatt over tre frø. En ordliste velger det eneste alternativet i teksten og ellers første alternativ. Den løser alltid gjenkjenning av navn og verb, men bare halvparten av første/siste navn, uten hele posisjonspar. Dette gir 75 % enkelttreff og 50 % hele par.

|Treff av 2304|Kjent mønster og verb|Nytt verb|Ny ordstilling|Begge nye|
|---|---:|---:|---:|---:|
|Micro siste|1572|1306|1390|1219|
|Micro snitt|1678|1436|1408|1202|
|Micro tredeler|1798|1527|1474|1253|
|Tilfeldig siste|1899|1619|1583|1323|
|Tilfeldig snitt|1897|1668|1561|1304|
|Tilfeldig tredeler|1976|1731|1585|1358|
|Ordliste|1728|1728|1728|1728|

|Hele par av 1152|Kjent mønster og verb|Nytt verb|Ny ordstilling|Begge nye|
|---|---:|---:|---:|---:|
|Micro siste|465|251|270|138|
|Micro snitt|569|329|265|93|
|Micro tredeler|681|419|357|175|
|Tilfeldig tredeler|835|612|437|226|
|Ordliste|576|576|576|576|

Tredeling gir flest enkelttreff blant Micro-metodene. Gevinsten mot siste token faller fra 226 til 34 treff når begge forhold endres. Med begge nye får Micro med tredeling 315/576 på hver navneposisjon, 340/576 på gjenkjenning og 283/576 på verb. Første og siste navn har motsatte fasiter og identiske inndata til hver sin avleser. De er derfor ikke uavhengige målinger. Kontrollmodellen med tilfeldig initialisering har fortsatt høyere treff med samme metode. Ingen dokumentert generell forbedring i Micro.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.7|Helsetningsmåling og ordlistekontroll|50 kodetester og tre fullførte jobber|Kun CI i PR #5|Nei|

Behold Micro 1.5. Neste forsøk bør bruke faktiske ordgrenser, kontrollere antall egenskaper og teste mot setninger der ordene flyttes uten at lengden øker. Hold ordgjenkjenning og rekkefølge adskilt.

## 2.8 · Ordgrenser ved lik setningslengde

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49230593328) bruker fire ord i begge mønstre. Eksempelvis blir «Eva hjalp Per hjemme» til «hjemme hjalp Eva Per». Vi beholder liten h i hjemme og utelater punktum. Hvert ord kodes separat med innledende mellomrom. Kjøringen sjekker at begge rekkefølger gir identiske grupper av tokens i endret rekkefølge. Verbet beholder andreplassen. Forsøket tester dermed flytting av navn og adverb, ikke fri flytting av verb.

Fra samme frosne representasjoner tar vi gjennomsnitt per ord eller per fjerdedel av tokenrekken, med høyst ett tokens forskjell mellom fjerdelene. Begge bruker fire vektorer per setning, samme regularisering og felles svarvektorer fra 2.6. Ordgrensene er gitt av forsøket. Avleseren trenes på mønsteret med hjemme sist og egne navn. Testen har fire sett med 768 spørsmål gjentatt for tre frø. Verbene er nye for avleseren i to sett. Malene skiller seg fra 2.7, så sammenlign innenfor denne kjøringen.

|Treff av 2304|Kjent mønster og verb|Nytt verb|Ny ordstilling|Begge nye|
|---|---:|---:|---:|---:|
|Micro fjerdedeler|1811|1590|1428|1215|
|Micro ordgrenser|1855|1575|1403|1245|
|Tilfeldig fjerdedeler|1997|1674|1544|1332|
|Tilfeldig ordgrenser|2005|1682|1545|1323|

|Hele par av 1152|Kjent mønster og verb|Nytt verb|Ny ordstilling|Begge nye|
|---|---:|---:|---:|---:|
|Micro fjerdedeler|682|493|392|198|
|Micro ordgrenser|722|472|369|238|
|Tilfeldig fjerdedeler|851|587|405|197|
|Tilfeldig ordgrenser|857|590|411|189|

Med kjente verb og ordgrenser går første og siste navn hver fra 453 til 249 av 576 når hjemme flyttes først. Navnegjenkjenning faller fra 390 til 329. Verb stiger fra 559 til 576, men verbet står fortsatt på samme plass. Oppgavene om første og siste navn speiler hverandre. Ved både nytt verb og ny ordstilling gir ordgrenser 30 ekstra enkelttreff og 40 ekstra hele par mot fjerdedeler. Gevinsten varierer med betingelsen. Disse forsøkene dokumenterer ikke at modellen selv finner ordgrenser eller forstår grammatisk rolle.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.8|Kontrollert flytting av adverb og to like store avlesere|52 kodetester og tre vellykkede jobber|Kun CI i PR #5|Nei|

Behold Micro 1.5. Neste forsøk bør måle om avleseren velger et navn ut fra absolutt plass eller rekkefølgen blant navnene. Varier plasseringen under trening og hold et tredje mønster utenfor. Rapporter navneoppgaver separat fra verb og bruk en enkel posisjonsregel som kontroll.

## 2.9 · Faste plasser eller relativ rekkefølge?

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49231710037) holder både Micro 1.5 og tilfeldig initialiserte grunnvekter frosne. Hver treningsvariant bruker 768 rader fordelt på tre avlesere med ordgrenser gitt. Fast trening bruker «Eva hjalp Per svært ofte». Variert trening bruker like mange av dette mønsteret og «svært ofte hjalp Eva Per». Begge prøves på «Eva hjalp ofte Per hjemme» og «hjemme hjalp Eva ofte Per», som holdes utenfor avlesertreningen. Alle har fem ord. Tokenlengde og adverb varierer.

Testen skiller mellom kjente og nye verb og bruker andre navn enn avlesertreningen. Fast regel prøver ord 1 og 3 og velger første alternativ hvis ordet mangler blant alternativene. Relativ regel finner posisjonene til begge oppgitte navn og velger tidligste eller siste. For gjenkjenning velger begge regler det eneste alternativet som finnes. Reglene får oppgavetypen. Første og siste navn måles på speilvendte oppgaver og er ikke uavhengige.

|Navneplassering, treff av 1152 per retning|Fast Micro|Variert Micro|
|---|---:|---:|
|Eva hjalp Per svært ofte|880|797|
|svært ofte hjalp Eva Per|585|798|
|Eva hjalp ofte Per hjemme|851|673|
|hjemme hjalp Eva ofte Per|526|590|

Tallene summerer begge verbgrupper og tre frø. Begge retninger gir identiske resultater for de lærte avleserne. På de to holdte mønstrene samlet er resultatet:

|Metode|Første /2304|Siste /2304|Hele par første /1152|Gjenkjenning /2304|
|---|---:|---:|---:|---:|
|Micro fast|1377|1377|321|1374|
|Micro variert|1263|1263|205|1386|
|Tilfeldig fast|1591|1591|457|1526|
|Tilfeldig variert|1600|1600|457|1500|
|Fast regel|1728|576|576|2304|
|Relativ regel|2304|2304|1152|2304|

Den faste regelen følger enkelte ganger feil navn systematisk. Den relative regelen får begge navn som alternativer og trenger bare tekstsøk. Perfekt resultat her er ingen prøve på fri navneidentifikasjon. Micro med variasjon vinner 64 treff på siste mønster, men taper 178 på det andre holdte mønsteret. Ved nye verb alene går plassering fra 686 til 622 av 1152. Vi finner ingen stabil gevinst av variasjon på disse strukturene.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|2.9|Relativ navneplassering med to holdte mønstre|54 kodetester og tre fullførte modelljobber|Kun CI i PR #5|Nei|

Behold Micro 1.5. Neste forsøk bør teste en felles avleser som skårer hvert ord med samme vekter og sammenligner kandidatenes plassering. Skill treff på navnegjenkjenning fra rekkefølge. Kontroller mot en avleser uten kontekst og test tre navn med ett distraherende navn.

## 3.0 · Felles avleser for ord og relativ plassering

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49241954951) bruker en lineær avleser med samme vekter på alle ordposisjoner. Vi trener på 512 setninger med to navn og merker hvilket ord som matcher hvert oppgitt navn. Hvert ord sammenlignes med kandidatens inngangsvektor gjennom elementvis produkt etter normalisering. Vi tilpasser en separat avleser per grunnmodell og representasjon. En eksplisitt regel sammenligner posisjonene med høyest skår. Lik posisjon teller som feil. For navnegjenkjenning sammenligner vi maksimal skår for et navn i teksten med et fraværende navn.

Testen bruker andre navn og verb enn avlesertreningen. Vi prøver to navn og tre varianter med et tredje navn før, mellom eller etter de to kandidatene. Hvert mønster har 256 setninger i 128 byttepar per frø. Kandidatene er oppgitt, og ordgrensene er kjent. Kontroll med eksakt tekstsøk skal løse alle par. Varianten uten kontekst bruker ordets egen inngangsvektor og kan dra direkte nytte av at identiske ord har samme vektor. Testen måler lokalisering, ikke fri personidentifisering eller hvem som utfører handlingen. Mønstrene har ulik ordlyd og lengde.

|Representasjon|Rekkefølge /3072|Hele par /1536|Begge posisjoner /3072|Nevnt navn /3072|
|---|---:|---:|---:|---:|
|Micro siste lag|1041|99|162|1635|
|Micro isolerte ord|3024|1492|2920|2860|
|Tilfeldig siste lag|1438|236|682|1656|
|Tilfeldig isolerte ord|3072|1536|3072|3064|
|Eksakt tekstsøk|3072|1536|–|–|

|Tredje navn|Micro siste lag, rekkefølge /768|Micro isolert, rekkefølge /768|Micro isolert, begge posisjoner /768|
|---|---:|---:|---:|
|Ingen|221|754|742|
|Før|272|746|726|
|Mellom|279|766|726|
|Etter|269|758|726|

Tallene summerer tre gjentakelser på samme prøve. På trepersonsprøvene fant isolert Micro begge posisjonene i 2178/2304 tilfeller. Eksakt tekstsøk løste alle rekkefølgeoppgavene. En kontekstvektor og en inngangsvektor trenger ikke ha sammenfallende koordinater. Svak elementvis matching viser derfor ikke at navn er slettet i siste lag. Ingen grunnvekter er endret. Behold Micro 1.5.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.0|Felles ordavleser og eksplisitt posisjonssammenligning|56 kodetester og tre vellykkede jobber|Kun CI i PR #5|Nei|

Neste forsøk bør sammenligne elementvis matching med en lært lineær projeksjon fra kontekst til inngangsrom. Mål posisjoner og rollevalg separat, med identiske navn i aktiv og passiv form og en kontroll der ren tekstmatching ikke avgjør rollen.

## 3.1 · Kobling fra kontekst til ord

[Modellkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49242791428) bruker 512 treningssetninger og 1024 prøvesetninger per frø. De to avleserne trenes bare på setninger med to personer. Testen har egne navn og verb og legger i halvparten av tilfellene til en kildeperson først i setningen, som i «ifølge Liv reddet Eva Per». Ordgrensene og de to aktuelle kandidatene er oppgitt. Kildepersonen er ikke et svaralternativ. Dette er ikke fri rollegjenkjenning.

Vi sammenligner direkte cosinuslikhet mot siste kontekstlag, samme metode etter lineær projeksjon til inngangsvektorene og isolert ordmatching. Projeksjonen er tilpasset med ryggregresjon på alle treningsord. En separat lineær avleser bruker gjennomsnittet av kontekstvektorene til å klassifisere aktiv eller passiv. En regel velger første kandidat i aktiv og siste i passiv. Samme posisjon for begge kandidater gir feil. Med fasitposisjoner er aktørtreff lik antallet riktige formklassifiseringer. Helt par krever riktig aktør også når navnene bytter plass. Tall fra 3.0 er ikke direkte sammenlignbare fordi både oppgaver og skåring er endret.

|Metode|Begge posisjoner /3072|Aktør /3072|Hele par /1536|
|---|---:|---:|---:|
|Micro direkte|247|823|89|
|Micro projisert|1300|1680|525|
|Micro isolert ord + kontekst|3072|2285|1057|
|Tilfeldig direkte|1022|1349|240|
|Tilfeldig projisert|1459|1626|460|
|Tilfeldig isolert ord + kontekst|3072|2091|965|

Med isolert oppslag ga Micro 1255/1536 aktørtreff ved to personer og 1030/1536 ved tre. Aktiv form ga 487/768 og 262/768, mens passiv ga 768/768 i begge. Alle passive eksempler inneholder ble og av. Resultatene kan derfor skyldes enkle kjennetegn. Det isolerte oppslaget matcher identiske ordvektorer. Treffene viser ikke selvstendig grammatisk forståelse i grunnmodellen. Projeksjon forbedrer treff mot direkte sammenligning, men den tilfeldige kontrollen lokaliserer flere navn med projeksjon.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.1|Lineær projeksjon og separat formklassifisering|58 kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

Behold Micro 1.5. Neste prøve bør ha aktive og passive setninger av lik lengde, med og uten kildeperson, s-passiv og aktive distraktorer med ble eller av. Sammenlign mot en eksplisitt markørregel. Rapporter begge former separat.

## 3.2 · Aktiv og passiv uten entydige markørord

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49243705730) gjenskaper formavleseren fra 3.1 med frosne grunnvekter. Begge aktuelle personer lokaliseres ved eksakt tekstsøk. Vi bruker samme regel om første eller siste kandidat som i 3.1. Hvert frø får de samme 4096 setningene. Alle har sju ord, eller ni med «ifølge» og en tredje person til slutt. Tokenlengden varierer. Fire aktive og fire passive mønstre bruker fire handlinger og begge personrekkefølger. Fasiten gjelder målhandlingen, for eksempel å redde i «Eva ble glad av å redde Per».

Kontrollregelen velger passiv når både ble og av forekommer. Den treffer tre av fire aktive mønstre og ett av fire passive. Alle passive eksempler inneholder fortsatt av, også s-passiv. Resultater gjelder disse syntetiske malene og isolerer ikke alle mulige språklige snarveier.

|Mønster|Micro uten kilde /768|Micro med kilde /768|
|---|---:|---:|
|Aktiv uten markører|100|35|
|Aktiv med ble|0|0|
|Aktiv med av|61|20|
|Aktiv med begge|0|0|
|Passiv med ble|768|768|
|Passiv med blir|708|757|
|S-passiv|737|753|
|Passiv med er blitt|662|728|

|Avleser|Aktiv /6144|Passiv /6144|Samlet /12288|
|---|---:|---:|---:|
|Micro|216|5881|6097|
|Tilfeldig grunnmodell|87|5877|5964|
|Markørregel|4608|1536|6144|

Micro valgte passiv 11809 av 12288 ganger. Den feiler også på aktive setninger uten markørene. Dette viser en kraftig skjevhet, men ikke at modellen bare bruker ble og av. I 3.1 var aktive treningssetninger kortere enn passive. Neste kontrollerte forsøk bør sammenligne den gamle avleseren med en trent på like lange aktive og passive setninger og variert bruk av markørene. Hold verb, navn og hele mønstre utenfor sluttprøvens treningsgrunnlag. Rapporter laveste treffprosent på tvers av formene.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.2|Åtte mønstre, kildeperson og markørregel|60 kodetester og tre vellykkede modelljobber etter korrigert arbeidsflyt|Kun CI i PR #5|Nei|

## 3.3 · Balansert trening av formavleseren

[Modellkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49244496790) sammenligner tre avlesere på samme prøve. Grunnvektene i Micro 1.5 og i den tilfeldig initialiserte kontrollen holdes faste. Hver avleser får 512 setninger, halvparten aktive. Opprinnelig opplegg følger 3.1 med tre mot fem ord. Neste opplegg bruker sju ord i begge former. Det tredje bruker også sju ord og varierer markørene i fire mønstre per form. Lik ordlengde innebærer også endret ordvalg og utelukker ikke ulik tokenlengde.

Prøven bruker fire andre verb, separate navn og åtte andre formuleringer, med og uten kildeperson. Seks eller åtte ord før eventuell kilde, samme fordeling per form. Flere grammatiske konstruksjoner er kjent fra treningen. Vi måler klassifisering av aktiv og passiv direkte. Det tilsvarer aktørvalg med oppgitte kandidater og korrekt plassering i disse malene. Samme 4096 tekster gjentas for tre frø. Foreslått terskel fastsatt før forsøket er minst 75 % per form for hvert frø. Dette kvalifiserer bare til videre prøving. Alle passive eksempler har fortsatt av.

|Grunnvekter og trening|Aktiv /6144|Passiv /6144|Totalt /12288|Frø over begge grenser|
|---|---:|---:|---:|---:|
|Micro opprinnelig|467|5670|6137|0/3|
|Micro lik lengde|1831|4951|6782|0/3|
|Micro variert|4109|3048|7157|0/3|
|Tilfeldig opprinnelig|365|5688|6053|0/3|
|Tilfeldig lik lengde|2547|3363|5910|0/3|
|Tilfeldig variert|3800|3912|7712|0/3|

Micro med variert trening ga 1167 av 1536 på aktive setninger med ble alene, men 669 av 1536 på s-passiv. Svakeste form steg fra 7,6 % til 49,6 %. Den tilfeldige kontrollen med variert trening traff oftere samlet. Forsøket dokumenterer endring i avleseren, ikke bedre grunnvekter. Ingen kandidat godkjennes. Behold 1.5 som referanse.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.3|Tre like store treningssett og separate formkrav|63 kodetester, tre modelljobber og 18 avlesertilpasninger|Kun CI i PR #5|Nei|

Neste forsøk bør sammenligne gjennomsnitt over setningen med lokal avlesning rundt målverbet. Bruk aktive og passive setninger med samme markørord, en kontroll uten ordstilling og en egen prøve uten oppgitt aktør der korrekt respons kan være ukjent.

## 3.4 · Lokal avlesning og ukjent aktør

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49245486314) trener treveis klassifisering av aktiv, passiv med oppgitt aktør og passiv med ukjent aktør. En regel kobler klassen til de to oppgitte navnene i tekstorden. Vi måler begge rollene samlet. Dette er ikke fri analyse av subjekt og objekt. Målverbets posisjon er gitt, og i passiv uten aktør er det andre navnet en kilde eller en person i nærheten.

Hver avleser får 1536 treningssetninger og 2304 prøvesetninger med andre navn og verb. Alle har sju ord. Hver klasse har 768 prøver per frø. Lokal avlesning sammenstiller ordet før, målverbet og ordet etter. Helsetningsmetoden tar et gjennomsnitt. Kontrollene bruker inngangsvektorer uten kontekst, med eller uten lokal rekkefølge. Lokale avlesere har tre ganger så mange egenskaper som gjennomsnittene. Siste kontekstlag kan også inneholde tidligere ord i setningen. Resultatene isolerer derfor ikke effekten av ordstilling alene.

Alle treningseksempler med ukjent aktør inneholder ifølge. Ett av tre prøvemønstre for ukjent bruker i stedet «av og til nær» og s-passiv. Dette endrer flere kjennetegn på én gang. I siste mønster betyr av i «av og til» ikke at en aktør følger.

|Metode|Aktiv /2304|Passiv med aktør /2304|Ukjent /2304|Samlet /6912|
|---|---:|---:|---:|---:|
|Micro helsetning|520|1433|584|2537|
|Micro lokal|1741|1672|256|3669|
|Micro ord uten rekkefølge|192|1900|1470|3562|
|Micro lokale inngangsvektorer|2216|1542|0|3758|
|Tilfeldig helsetning|852|1647|435|2934|
|Tilfeldig lokal|1860|1476|472|3808|
|Tilfeldig ord uten rekkefølge|426|2174|1418|4018|
|Tilfeldig lokale inngangsvektorer|2304|1548|64|3916|

Samme tekster vurderes med tre frø. Ved oppgitt aktør fikk lokal Micro 3413/4608 mot 1953/4608 med helsetning. Når aktøren manglet valgte lokal Micro en person 2048 av 2304 ganger. Uten ifølge fikk den 2/768. Ord uten rekkefølge ga 1466/1536 med ifølge og 4/768 uten. Dette støtter ikke pålitelig vurdering av manglende informasjon. Ingen variant innføres i drift. Behold Micro 1.5.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.4|Verbvindu, tre klasser og kontroller uten kontekst|66 kodetester, tre jobber og 24 avlesertilpasninger|Kun CI i PR #5|Nei|

Neste forsøk bør skille spørsmålet om aktøren finnes fra valget mellom navn. Kryss kildeuttrykk med både oppgitt og ukjent aktør i trening og prøve. Mål hvor ofte en person blir feilaktig utpekt og hvor ofte avleseren avstår når det finnes svar.

## 3.5 · Finnes svaret i teksten?

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49247843609) sammenligner direkte klassifisering i tre klasser med to avgjørelser. Først avgjør en lineær avleser om teksten navngir aktøren. Dersom den gjør det, velger en annen avleser mellom de to aktuelle personene. Den andre er kun trent på oppgaver med oppgitt aktør. Begge bruker fast nullgrense. Metodene bruker samme 2048 treningssetninger og samme 2048 prøvesetninger per frø. Vi tester gjennomsnitt over hele setningen, tre ord rundt målverbet og begge representasjonene sammen.

Halvparten mangler aktør, resten er likt fordelt mellom aktiv og passiv med aktør. Hver tekst finnes med og uten kildeperson til slutt. Kildepersonen er utelatt fra svaralternativene, men er med i teksten. Ordgrenser, målverb og kandidatrekkefølge er oppgitt. De tre frøene bruker samme prøvesett. Dette måler atferd ved manglende informasjon i faste norske maler, ikke generell kalibrering. Prøven er forskjellig fra 3.4.

|Micro|Riktig person|Feil person|Unødvendig ukjent|Utpeking uten grunnlag|Riktig ukjent|Totalt riktig /6144|
|---|---:|---:|---:|---:|---:|---:|
|Hel direkte|656|311|2105|765|2307|2963|
|Hel to trinn|534|365|2173|551|2521|3055|
|Lokal direkte|1856|552|664|1776|1296|3152|
|Lokal to trinn|1402|1022|648|1848|1224|2626|
|Kombinert direkte|1432|379|1261|1339|1733|3165|
|Kombinert to trinn|1112|734|1226|1419|1653|2765|

De første tre tallkolonnene gjelder 3072 oppgaver med svar, de neste to gjelder 3072 uten. Helsetning i to trinn ga 370 utpekinger uten grunnlag uten kilde mot 181 med kilde av 1536 i hver gruppe. Lokal avlesning ser ikke kildetillegget og ga 924 i begge. Beste samlede treff på denne prøven var 3165, mot 3072 ved alltid å svare ukjent. Beste tilfeldig initialiserte kontroll ga 2856. To trinn reduserte ikke feilutpekinger konsekvent. Ingen variant innføres.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.5|Direkte og todelt vurdering av informasjon og aktør|68 kodetester og tre fullførte modelljobber|Kun CI i PR #5|Nei|

Neste forsøk bør velge avståelsesgrense på et eget valideringssett. Mål både svarandel og andel rette blant avgitte svar. Kontroller med nye setningsmønstre og en referanse som alltid svarer ukjent. Behold Micro 1.5.

## 3.6 · Kalibrering og valg av svargrense

[Kontrollkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49249276724) bruker kombinert direkte avlesning fra 3.5 med Micro 1.5. Trening har 2048 setninger. To separate deler av 3.5-prøven med 1024 setninger hver brukes til temperaturvalg og grensevalg. De deler maler og ord, men ingen identiske setninger. Sluttprøven har 1024 andre setninger med nye navn og verb for avleseren, halvparten med ukjent aktør. Tre frø vurderes på samme prøve. Målverbets posisjon og kandidatrekkefølge er gitt.

Temperaturen velges ved lavest kryssentropi over tre klasser. Vi velger høyeste sannsynlighet blant de to personene og svarer ukjent under grensen. Grensen velges i trinn på 0,01 ved flest riktige totalt på validering. Ved likhet prioriteres færre grunnløse utpekninger og så høyere grense. Dette optimaliserer samlet treff, ikke en bestemt minstepresisjon. Vanlig svarvalg bruker høyeste skår av alle tre klassene.

Sikkerheten evalueres for beste personforslag på alle spørsmål, også dem modellen avstår fra. Brier er gjennomsnittlig kvadratfeil mot faktisk treff. Kalibreringsfeil (ECE) vekter absolutt avstand mellom anslått sikkerhet og treffandel i ti intervaller etter antall svar. Begge er bedre ved lavere verdi. Skårene før temperaturvalg bruker temperatur én. Målingene lagres per frø i confidence.json.

|Frø|Temperatur|Grense|Oppgitte navn /1024|Rett navn|Samlet treff før → etter|
|---|---:|---:|---:|---:|---:|
|42|0,5|0,42|609|449|832 → 801|
|43|0,2|0,99|36|36|628 → 548|
|44|0,5|1,00|0|0|612 → 512|

|Metode|Navnesvar /3072|Rett navn|Utpekt uten grunnlag /1536|Unødvendig ukjent /1536|Samlet rett /3072|
|---|---:|---:|---:|---:|---:|
|Vanlig|1847|1188|652|341|2072|
|Valgt grense|645|485|160|1051|1861|
|Alltid ukjent|0|0|0|1536|1536|

Presisjon blant oppgitte navn steg fra 64,3 % til 75,2 %, men svarandelen falt fra 60,1 % til 21,0 %. Presisjon er udefinert når ingen navn oppgis. Ved frø 42 økte antall grunnløse utpekninger fra 139 til 160. Gjennomsnittlig Brier falt fra 0,2153 til 0,2085, mens gjennomsnittlig ECE økte fra 0,1303 til 0,1398. Ingen stabil forbedring. Samlet treff falt for alle frø. Behold vanlig svarvalg som kontroll og Micro 1.5 som referanse.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.6|Temperaturvalg, svargrense og kalibreringsmåling|68 kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

Neste forsøk bør sammenligne svargrenser ved samme svarandel, med minstekrav til dekning og validering på flere separate malfamilier. Bruk ny sluttprøve og rapporter resultatene per frø.

## 3.7 – Hvor ofte bør Micro oppgi et navn?

[Modellkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49250217965) · [Forsøk](answer_rate/run.py)

Vi beholder Micro 1.5, samme lineære avlesning og temperaturtilpasning som i 3.6. For hvert frø velges én grense per metode på to like store valideringssett, det tidligere valideringssettet og sluttprøven fra 3.6. Kravet er minst 40 % navnesvar på hvert sett. Vi maksimerer samlet antall korrekte svar inkludert «ukjent», deretter færrest grunnløse navn og høyest grense. Vi fryser grensen før sluttprøven. Under 410 navnesvar av 1024 på en ny familie betyr at kravet ikke holdt der.

Som separat diagnose rangerer vi alle oppgaver i hver familie og velger de 512 høyeste skårene uten fasit. Dette krever tilgang til hele bunken. Det gir ingen garanti for enkeltsvar i drift. Vi sammenligner sannsynligheten for beste navn før og etter temperaturjustering samt avstanden i modellskår fra beste navn til sterkeste konkurrent, inkludert «ukjent». Avstanden omformes med sigmoid før grensesøk.

A starter med et navn. B starter med «I går» og flytter verbet foran subjektet i aktiv form. Andre setningsledd varierer også, så en forskjell kan ikke tilskrives ordstilling alene. Hver familie har 256 aktive, 256 passive med oppgitt aktør og 512 uten oppgitt aktør. Verbet og navnealternativene er gitt. De samme 2048 konstruerte setningene brukes for alle tre frøene. Dette er en avgrenset rolleprøve.

Ved nøyaktig 512 navnesvar viser tabellen antall riktige navn. For fast grense vises riktige navn av oppgitte navn. Siste kolonne viser Brier og kalibreringsfeil (ECE med ti intervaller) for beste navn på alle oppgaver. Lavere er bedre.

|Familie|Frø|Metode|Riktig ved 50 %|Fast grense|Grunnløse navn ved fast grense|Brier / ECE|
|---|---|---|---|---|---|---|
|A|42|raw|422|455/663|206|0.188 / 0.276|
|A|42|temp|423|447/592|144|0.139 / 0.201|
|A|42|margin|423|435/542|105|–|
|A|43|raw|354|315/424|109|0.214 / 0.145|
|A|43|temp|350|324/461|137|0.199 / 0.103|
|A|43|margin|346|326/473|145|–|
|A|44|raw|322|385/784|394|0.230 / 0.147|
|A|44|temp|314|388/784|389|0.224 / 0.114|
|A|44|margin|301|384/762|369|–|
|B|42|raw|351|350/492|35|0.195 / 0.246|
|B|42|temp|352|343/448|11|0.163 / 0.250|
|B|42|margin|359|328/424|0|–|
|B|43|raw|222|204/430|170|0.203 / 0.132|
|B|43|temp|226|240/575|203|0.273 / 0.298|
|B|43|margin|231|257/604|210|–|
|B|44|raw|374|374/504|108|0.170 / 0.290|
|B|44|temp|374|378/589|173|0.119 / 0.245|
|B|44|margin|375|378/616|196|–|

Alle 18 kombinasjoner holdt gulvet på 40 % med fast grense, men svarandelen varierte fra 41,4 til 76,6 %. Ved lik svarandel fikk raw 2045 av 3072 navn riktig, temp 2039 og margin 2035. Margin vant på B med 965 mot 947 for raw, men tapte på A med 1070 mot 1098. Gjennomsnittlig ECE falt fra 0,189 til 0,139 på A og steg fra 0,222 til 0,264 på B etter temperaturjustering. Vi har ingen stabil vinner.

Feiltypene skifter. Ved halv svarandel med raw var alle 438 feil i A utpekninger uten oppgitt aktør. I B var 354 av 589 feil slike utpekninger og 235 var feil person med kjent aktør. Neste pakke bør isolere dette med par av identiske utsagn der bare tidsleddet flyttes, og skille aktiv og passiv form. Behold Micro 1.5 og ujustert skår som referanse.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.7|To sluttprøver, lik svarandel og validerte grenser|Fire nye kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

## 3.8 – Samme aktør i fire formuleringer

[Modellkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49252376323) · [Forsøk](paraphrase/run.py)

Hovedmålet er andelen grupper med riktig person i alle fire formuleringene. Hver av 256 grupper kombinerer aktiv og passiv form med «på fredag» sist i hovedsetningen eller først. En eventuell kilde står alltid sist. To ekstra kontrollsetninger per gruppe utelater aktøren og nevner en annen person som sov. Fasit der er «ukjent». Vi teller også hvor ofte svaret skifter når tidsleddet flyttes innen samme form. Et stabilt svar kan være feil.

Eksempel med samme aktør i alle fire setninger

- Guro inviterte Sondre på fredag.
- På fredag inviterte Guro Sondre.
- Sondre ble invitert av Guro på fredag.
- På fredag ble Sondre invitert av Guro.

Micro 1.5 er frosset. To lineære avlesninger trenes per frø på 2048 eksempler hver. I mixed flyttes «i går» fremst i 512 av de 1024 setningene med kjent aktør. Det medfører også inversjon i aktiv form. Alle eksemplene uten oppgitt aktør står uendret. Dette kan skape en utilsiktet kobling mellom foranstilt tid og kjent aktør. Vi kontrollerer derfor både de nye setningene uten aktør og den gamle prøven fra 3.6. Vi bruker høyeste skår blant to navn og «ukjent», uten svargrense. For å anbefale bytte krever vi flere helt riktige grupper per frø uten tap på kontrollene eller den gamle prøven.

Testen gir verbposisjon og navnealternativer. Navnene er adskilt fra avlesningens treningsnavn. Gruppene deler maler, og de samme 1536 setningene gjentas for tre frø. Resultatene må tolkes innenfor dette forsøket.

Alle tall er antall riktige svar. Hvert par viser tidsleddet sist / først. Hver enkelt form har 256 oppgaver per frø.

|Frø|Avlesning|Aktiv|Passiv|Ukjent|Alle fire av 256|Gammel prøve av 1024|Derav ukjent av 512|
|---|---|---|---|---|---|---|---|
|42|base|207 / 46|243 / 255|219 / 254|43|832|373|
|42|mixed|197 / 182|249 / 256|229 / 61|146|815|359|
|43|base|172 / 97|239 / 256|231 / 29|72|628|295|
|43|mixed|167 / 104|250 / 256|183 / 7|70|628|308|
|44|base|129 / 73|228 / 108|149 / 75|22|612|216|
|44|mixed|142 / 63|228 / 239|166 / 190|47|570|187|

Samlet økte antall grupper med fire riktige fra 137 til 263 av 768 (17,8 % til 34,2 %). Ved frø 43 falt tallet fra 72 til 70. Antall svarskifter i aktiv form falt fra 465 til 425 av 768, i passiv fra 189 til 54. På de 3072 setningene med kjent aktør falt feil person fra 427 til 262 og uriktig «ukjent» fra 592 til 477.

På kontrollene uten aktør økte grunnløse utpekninger fra 579 til 700 av 1536. Av økningen på 121 kom 100 når tidsleddet stod først. Dette er forenlig med skjevheten i treningsopplegget. Den gamle prøven falt fra 2072 til 2013 riktige av 3072. Behold base som referanse. Prøv i 3.9 et balansert opplegg med lik andel foranstilt tid i hver svarklasse, og sammenlign alle tre avlesninger på nye setninger med flere tidsuttrykk.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.8|Parvise rolleprøver og endret trening av avlesning|Fire nye kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

## 3.9 – Balansert plassering av tidsledd

[Oppsett](time_order/run.py) · [Kontrolltester](time_order/test_time.py)

Vi sammenligner fire lineære avlesninger av frosset Micro 1.5 med 2048 treningssetninger hver. Base og mixed gjentar 3.8. Late bygger på mixed og legger til «i går» i fortid og «i dag» i presens etter verbet i alle setninger uten oppgitt aktør. Balanced bruker samme ord som late og flytter tidsleddet fremst i halvparten av disse setningene. Dermed står tidsleddet først i 50 % av hver svarklasse. Sammenligningen med late isolerer endret plassering med tilhørende inversjon. Tempus og tidsuttrykk kan fortsatt gi ledetråder.

De tre nye prøvene bruker «i morges», «sist mandag» og «for to dager siden» på de samme 256 gruppene. Hver gruppe har fire formuleringer med kjent aktør og to med ukjent. Vi måler alle fire riktige og grunnløse navnesvar separat. Vi gjentar også prøvene fra 3.8 og 3.6. Verbet og to navnealternativer er gitt. Setningene er konstruert og deler innhold på tvers av tidsuttrykk og frø.

Før bytte krever vi per frø flere helt riktige grupper enn base på de nye prøvene samlet, uten flere grunnløse svar eller lavere treff på 3.6. Vi undersøker også om balansering reduserer gjetting sammenlignet med mixed og late.

[Kjøring med tre frø](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49253413783)

|Frø|Avlesning|Fire riktige av 768|Grunnløse navn av 1536|Feil person av 3072 kjente|Uriktig ukjent av 3072 kjente|3.8 fire riktige av 256|3.6 treff av 1024|
|---|---|---|---|---|---|---|---|
|42|base|16|204|360|584|43|832|
|42|mixed|146|847|299|530|146|815|
|42|late|140|950|505|360|113|651|
|42|balanced|5|369|544|594|35|689|
|43|base|105|604|163|745|72|628|
|43|mixed|81|783|249|700|70|628|
|43|late|37|856|567|438|45|502|
|43|balanced|9|737|356|721|3|562|
|44|base|46|612|502|902|22|612|
|44|mixed|65|491|309|932|47|570|
|44|late|41|705|665|466|30|493|
|44|balanced|8|641|526|725|17|521|

Balanced reduserte grunnløse navn fra 2511 til 1747 av 4608 mot late, men base hadde bare 1420. Fire riktige falt fra 167 av 2304 for base til 22 for balanced. Mixed fikk 292, men ga 701 flere grunnløse navn enn base. 3.8 og 3.6 ble reprodusert for base og mixed. Balanced gikk tilbake på 3.6 for alle tre frø. Ingen erstatter base.

|Tidsledd først|Base aktiv|Mixed aktiv|Late aktiv|Balanced aktiv|Balanced passiv|
|---|---|---|---|---|---|
|I morges|58|281|203|14|764|
|Sist mandag|7|72|27|0|624|
|For to dager siden|140|25|77|14|744|

Tallene er riktige av 768 per celle, med gjentatte setninger på tvers av frø. For «sist mandag» traff balanced 452 av 768 i aktiv form når tidsleddet kom etter objektet. Null treff med tidsleddet først er et avgrenset funn i denne testen. Det fastslår ikke årsaken.

Neste pakke bør teste om avlesningen trenger begge navnene eksplisitt. I «Sist mandag filmet Oskar Stian» får vinduet rundt verbet bare med «mandag filmet Oskar», mens setningsgjennomsnittet omfatter begge navnene. Sammenlign med egne vektorer for begge navneposisjonene, samme treningsdata og nye tidsuttrykk. Behold kontrollene uten aktør og rapporter feil person separat fra «ukjent».

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|3.9|Balansert tidsplassering og kontroll med samme ord|Fire nye kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

## 4.0 – Trenger avlesningen begge navnene?

[Forsøk](candidates/run.py) · [Tester](candidates/test_candidates.py)

Hypotesen fra 3.9 er at ett navn kan havne utenfor det lokale vinduet. Micro 1.5 holdes frosset. For hver treningsbank fra 3.9 (base, mixed og balanced) trenes tre lineære avlesninger på nøyaktig samme 2048 eksempler med samme regularisering.

- Window bruker setningsgjennomsnitt og tre ord rundt og med verbet.
- Edges legger til første og siste ord før eventuell kildeangivelse. Disse kan også være navn.
- Names legger i stedet til vektorene for begge navnene i tekstens rekkefølge. En regel for store bokstaver og kjente tidsuttrykk finner posisjonene i disse konstruerte setningene. Den bruker ikke fasiten. Dette er ingen test av fri navnegjenkjenning.

Vi gjentar 3.6 og de tre prøvene fra 3.9. Sluttprøvene bruker «i natt», «forrige uke» og «for tre uker siden» med 16 nye navn og fire andre verb enn i 3.9. De deler maler og hendelser. Hvert frø får de samme 4608 nye setningene, fordelt på 768 grupper med fire kjente og to ukjente aktører per gruppe.

Primær sammenligning er names mot window og edges med base. Kravet for å anbefale names er flere grupper med fire riktige enn begge kontroller for hvert frø, uten flere grunnløse navnesvar eller lavere treff på 3.6 enn window. Vi undersøker mixed og balanced separat for å se om effekten avhenger av treningen.

[Tre modellkjøringer](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49254391905)

Samlet over tre frø. Aktiv først viser riktig aktør ved foranstilt tidsledd i aktiv form. Feil person og feilaktig «ukjent» gjelder de 9216 setningene med kjent aktør.

|Trening|Avlesning|Fire riktige / 2304|Aktiv først / 2304|Grunnløse navn / 4608|Feil person|Feilaktig ukjent|3.9 fire riktige / 2304|3.6 treff / 3072|
|---|---|---|---|---|---|---|---|---|
|base|window|368|541|861|847|2387|167|2072|
|base|edges|74|182|887|1091|3538|43|2231|
|base|names|458|702|1107|1003|1462|309|2373|
|mixed|window|624|832|1465|763|2138|292|2013|
|mixed|edges|426|659|1889|983|2396|294|2156|
|mixed|names|930|1008|1744|790|927|939|2369|
|balanced|window|622|800|1851|1300|1285|22|1772|
|balanced|edges|166|191|1505|2407|1006|34|1458|
|balanced|names|734|806|1572|1118|994|134|1820|

Primær sammenligning med base. De tre siste kolonnene viser grupper med fire riktige av 256.

|Frø|Avlesning|Fire riktige / 768|Grunnløse navn / 1536|3.6 treff / 1024|I natt|Forrige uke|For tre uker siden|
|---|---|---|---|---|---|---|---|
|42|window|110|378|832|57|14|39|
|42|edges|2|711|865|2|0|0|
|42|names|237|469|905|147|0|90|
|43|window|183|110|628|84|6|93|
|43|edges|51|112|804|26|3|22|
|43|names|96|71|784|57|5|34|
|44|window|75|373|612|75|0|0|
|44|edges|21|64|562|21|0|0|
|44|names|125|567|684|119|6|0|

På base økte helt riktige grupper fra 368 til 458 av 2304. Names reduserte uriktig «ukjent» med 925, men valgte feil person 156 flere ganger og oppga grunnløst navn 246 flere ganger. Treff på 3.6 steg ved alle frø. Ved frø 43 falt helt riktige grupper fra 183 til 96. Ved 42 og 44 økte grunnløse svar. Kravet for bytte er ikke oppfylt.

Mixed med names fikk flest hele grupper riktig (930), men ga 1744 grunnløse svar. Med balanced falt grunnløse svar mot eget window ved alle frø (816 til 658, 617 til 559 og 418 til 355). Likevel falt hele grupper ved frø 43 og treff på 3.6 ved frø 42. De opprinnelige vinduene gjentok resultatene fra 3.9 og 3.6. Behold base med window som referanse.

Neste forsøk bør skille spørsmålet «Er aktøren oppgitt?» fra «Hvilket navn er riktig?». Bruk samme treningsbank og sammenlign to separate klassifikatorer med dagens treveisvalg ved lik svarandel. Legg inn par med samme tidsledd og verb der bare opplysningen om aktøren endres. Mål særlig «forrige uke», der names på base bare løste 11 av 768 grupper, og bruk også nye tidsuttrykk.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|4.0|To navnevektorer og kontroll med samme dimensjon|Fire nye kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

## 4.1 – Er aktøren oppgitt, og hvem er det?

[Forsøk](two_stage/run.py) · [Tester](two_stage/test_two.py)

Micro 1.5 er frosset. Vi bruker base fra 4.0 og sammenligner samme tre beslutningsregler med og uten eksplisitte navnevektorer. Joint velger mellom første navn, andre navn og «ukjent». Gate bruker en egen klassifikator for om aktøren er oppgitt og beholder navnevalget fra joint. Split bruker den samme første beslutningen som gate og velger deretter navn med en egen klassifikator trent på de 1024 kjente tilfellene. Alle får samme 2048 treningseksempler totalt. Alle klassifikatorene er lineære med samme regularisering.

I hver gruppe er det fire former med samme personer og tidsledd. Aktiv og passiv med «av» angir en aktør. «Hos» og «i nærheten av» angir sted. Vi krever riktig person ved «av» og «ukjent» ved «hos» for å godkjenne paret. Setningene varierer mellom «forrige uke», «i april» og «for fem dager siden», med tidsledd først eller sist og med eller uten kilde. De 6144 konstruerte setningene gjentas ved tre frø. Verbposisjonen er gitt og navnene finnes med samme regel som i 4.0.

Hovedmålet er færre grunnløse navn og flere riktige navnesvar ved lik svarandel for split mot joint med navnevektorer. I hver tidsgruppe velges de 1024 høyeste differansene mellom beste navneskår og ukjent for joint, eller mellom kjent og ukjent for gate og split. Dette er en diagnose på hele settet. Vi måler også vanlig enkeltbeslutning med grense null. For å anbefale bytte må begge hovedmål holde for hvert frø, uten flere grunnløse navn med fast grense eller svekkelse på 3.6. Vi gjentar dessuten «forrige uke» fra 4.0 separat.

[Modellkjøringer](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49255335448)

Ved halv svarandel er det 9216 navnesvar per rad. Par telles av 4608. De to siste kolonnene bruker fast grense.

|Grunnlag|Regel|Riktig navn|Grunnløst navn|Feil person|Riktige par|3.6 av 3072|4.0 forrige uke av 768|
|---|---|---|---|---|---|---|---|
|window|joint|6351|1946|919|2603|2072|20|
|window|gate|6182|2067|967|2185|2104|10|
|window|split|5514|2067|1635|2186|2090|0|
|names|joint|6612|1566|1038|2635|2373|11|
|names|gate|6617|1451|1148|2539|2429|7|
|names|split|6324|1451|1441|2490|2418|8|

Med fast grense på de nye prøvene, samlet over tre frø.

|Grunnlag|Regel|Navnesvar av 18432|Riktig navn|Grunnløst navn|Feil person|Riktige par|
|---|---|---|---|---|---|---|
|window|joint|9119|6239|1980|900|2583|
|window|gate|8788|5927|1933|928|2194|
|window|split|8788|5268|1933|1587|2195|
|names|joint|9325|6562|1702|1061|2567|
|names|gate|8681|6272|1305|1104|2497|
|names|split|8681|6014|1305|1362|2452|

Primær sammenligning med navnevektorer.

|Frø|Regel|Riktig ved 50 %|Grunnløse ved 50 %|Grunnløse ved fast grense|3.6 av 1024|
|---|---|---|---|---|---|
|42|joint|2361|454|364|905|
|42|split|2360|288|136|891|
|43|joint|2351|604|619|784|
|43|split|2209|665|547|780|
|44|joint|1900|508|719|684|
|44|split|1755|498|622|747|

Med navnevektorer og lik svarandel falt grunnløse svar med 115 fra joint til split. Feil person økte med 403. Resultatet ble 288 færre riktige navnesvar. Gate ga fem flere riktige enn joint, men løste 96 færre «av/hos»-par. Siden gate og split svarer på nøyaktig samme oppgaver, skyldes tapet på 293 riktige fra gate til split selve navnevalget. Med fast grense svarte split på 644 færre oppgaver enn joint. Kravene for bytte er ikke oppfylt. Behold tidligere referanse.

Ved lik svarandel med names og joint var 1432 av 1566 grunnløse svar knyttet til «hos», mot 134 ved «i nærheten av». Begge forekommer 4608 ganger. Den siste formen finnes også i treningsbanken. Med split var tallene 1303 og 148. Vi kan ikke slutte at modellen forstår sted generelt.

Neste forsøk bør teste generalisering til ukjente stedsuttrykk. Hold hele uttrykk utenfor treningen, bytt hvilke som holdes utenfor og mål både presisjon og riktige kontrastpar. Inkluder tilfeller med reell aktør og sted samtidig, slik at en stedsangivelse alene ikke avgjør svaret.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|4.1|Separat beslutning om aktør og navnevalg, kontrollvariant og kontrastpar|Fire nye kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

## 4.2 – Hvem handlet, og hvem angir stedet?

[Forsøk](location/run.py) · [Tester](location/test_location.py)

Vi utvider oppgaven til tre navn eller «ukjent». Eksempelparet «Bjarne ble malt av Ingrid hos Malene» og «Bjarne ble malt før Ingrid hos Malene» krever henholdsvis Ingrid og ukjent. Vi flytter også stedsleddet fremst og tester aktive setninger og passiv uten oppgitt aktør med bare to navn. Manglende tredje kandidat sperres ved svar. Verbposisjonen og navnelistene er gitt. Mikro-modellen er frosset. Window bruker gjennomsnitt og verbvindu, names får i tillegg vektorene for navnene i tekstrekkefølge.

Fire like store treningsbanker utelater etter tur «hos», «bak», «ved siden av» og «i nærheten av». Hver avlesning får 4608 eksempler med tre uttrykk. Vi tester alle fire på samme 3072 setninger med andre navn og verb. Hvert uttrykk har én avlesning uten og tre med erfaring fra uttrykket per frø. «Usett» gjelder bare avlesningen. Testene deler maler og gjentas for tre frø. En person som angir sted kan aldri være fasit i denne banken.

Et par er riktig bare hvis modellen både velger riktig person ved «av» og avstår ved «før» eller «etter». Treningen har bare «før». I testen følger tidsordet hvilken vei navneparet er ordnet. Forskjeller mellom disse undergruppene kan derfor også skyldes navnene. Halvparten av enkeltoppgavene har kjent aktør. Presisjon er riktige navn delt på oppgitte navn. Vi krever bedre partreff og presisjon uten flere grunnløse navn ved hvert frø før names foretrekkes på usette uttrykk. Forsøket tester rollen til stedsleddet, ikke fri tekstgenerering. Svarrommet er endret siden 4.1.

[Modellkjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49256855102)

Usette uttrykk. Det er 384 grupper per uttrykk over tre frø og 768 par. Grunnløse navn telles av 1152. Stedsfeil teller alle valg av personen som angir stedet, inkludert feil som også inngår i grunnløse navn.

|Uttrykk|Avlesning|Riktige navn / navnesvar|Presisjon|Grunnløse navn|Riktige par|Stedsfeil|
|---|---|---|---|---|---|---|
|hos|window|1069/1186|90,1 %|64|644|71|
|hos|names|1057/1248|84,7 %|126|574|87|
|bak|window|1100/1218|90,3 %|81|646|47|
|bak|names|1086/1290|84,2 %|150|579|74|
|ved siden av|window|1075/1389|77,4 %|243|596|148|
|ved siden av|names|1086/1417|76,6 %|266|500|118|
|i nærheten av|window|1063/1233|86,2 %|98|632|108|
|i nærheten av|names|1027/1212|84,7 %|96|573|53|

Samlet sammenligning. Hver rad for sett uttrykk har tre ganger så mange vurderinger.

|Trening|Avlesning|Presisjon|Riktige par|Grunnløse av ukjente|Par med før|Par med etter|
|---|---|---|---|---|---|---|
|Usett|window|85,7 %|82,0 %|10,5 %|88,7 %|75,3 %|
|Usett|names|82,4 %|72,5 %|13,8 %|87,9 %|57,0 %|
|Sett|window|90,9 %|85,9 %|7,1 %|93,3 %|78,5 %|
|Sett|names|85,1 %|76,3 %|12,4 %|91,3 %|61,4 %|

Usette uttrykk per frø.

|Frø|Avlesning|Presisjon|Riktige par / 1024|Grunnløse / 1536|
|---|---|---|---|---|
|42|window|96,1 %|970|45|
|42|names|92,8 %|905|83|
|43|window|85,4 %|807|111|
|43|names|83,4 %|751|182|
|44|window|77,0 %|741|330|
|44|names|72,5 %|570|373|

Window vant på alle tre hovedmål ved alle frø. Ved usette uttrykk var 4307 av 5026 navnesvar riktige for window, mot 4256 av 5167 for names. Window løste 2518 av 3072 par, mot 2226. Names valgte sjeldnere personen som angir stedet (332 mot 374), men ga flere grunnløse navn totalt (638 mot 486). For passiv med bare to navn var det omvendt (55 mot 178 grunnløse navn). Ikke bytt til names.

«Ved siden av» stod for 243 av de 486 grunnløse navnene med window. Det andre uttrykket som slutter med «av», «i nærheten av», ga 98. Ordet «av» alene forklarer dermed ikke forskjellen. Presisjonen for window varierte fra 77,0 til 96,1 % mellom frø. Dette er funn på konstruerte setninger og ingen direkte forbedringsmåling mot 4.1.

Neste forsøk bør krysse «før» og «etter» med samme navn i begge rekkefølger og variere plasseringen av stedsleddet. Ta med en person som både er aktør og vert, og prøv nye setningsmaler der aktøren ikke kan finnes bare ved posisjon. Behold window som kontroll.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|4.2|Fire roterende stedsuttrykk, tre navnevalg og kontrastpar|Fire nye kodetester og tre vellykkede modelljobber|Kun CI i PR #5|Nei|

## 5.0 – Videre trening av grunnmodellen

[Materiale](micro5/corpus.py) · [Trening og evaluering](micro5/run.py) · [Datakontroller](micro5/test_micro.py)

To varianter starter fra de samme Micro 1.5-vektene per frø. Alle modellparametere kan oppdateres. Arkitektur og tokenisering beholdes. Ingen apper, eksterne datasett eller brukerdata inngår i det nye materialet.

|Variant|Læringsmål|
|---|---|
|Base|Micro 1.5 uten nye oppdateringer|
|QA|Kryssentropi på lengdenormalisert skår for Ja og Nei|
|Joint|Samme mål pluss 0,2 ganger tapet for neste token i de nye norske utsagnene|

Materialet er egenprodusert og syntetisk. 768 par gir 1536 unike oppgaver i fire like store emner. Vi kontrollerer dubletter, fasitbalanse og eksakt tekstoverlapp med tidligere treningsspørsmål og prøvene som brukes her. Det er ingen uavhengig språkvask eller kontroll mot hele det opprinnelige førtreningskorpuset. «Ukjent» betyr holdt utenfor denne finjusteringen. Trening og prøve deler enkelte spørsmål og grammatiske mønstre.

Hver variant får 192 AdamW-steg med læringsrate 0,0001 og gradientnorm maksimalt 1. Hvert steg inneholder 16 nye oppgaver og fire fra treningsbanken til 1.5. De nye oppgavene forekommer nøyaktig to ganger. Frø 42, 43 og 44 styrer rekkefølgen. Samme frø gir samme oppgaver til begge variantene. Sluttvektene lagres og leses tilbake. Rapporten inneholder kontrollsummer, kvadrert vektendring, læringstap og treff per oppgave. Ingen modell velges underveis.

### Krav for å erstatte 1.5

På 512 nye spørsmål kreves minst 55 % riktige og minst fem prosentpoeng over 1.5 for hvert frø. Krev også flere helt riktige par av 256, høyst fem prosentpoeng tap på hver av de fire tidligere prøvene og ingen nedgang på de 24 spørsmålene til 12 korte tekster. De små tekstprøvene gir en indikasjon, ikke et generelt mål på norskkompetanse. Vi måler også gjennomsnittlig negativ loggsannsynlighet per token (NLL) for selve tekstene uten spørsmål. Lavere er bedre. Endret NLL er ikke alene nok for godkjenning.

Tidligere prøver gjelder tidsrekkefølge, negasjon, grupper (160 hver) og roller (1024). De tre første sammenlignes oppgave for oppgave med lagret 1.5-rapport. De nye gjelder aktør, om aktøren er oppgitt, tidsrekkefølge og skille mellom sted og aktør (128 hver). Hvert par har ett ja og ett nei. Et fast svar gir 50 % enkelttreff og null komplette par.

[Trening og modellfiler](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49257815736)

|Frø|Modell|Nye av 512|Hele par av 256|Tekst av 24|Tekstpar av 12|NLL|Tid|Negasjon|Gruppe|Roller|Godkjent|
|---|---|---|---|---|---|---|---|---|---|---|---|
|42|base|246|26|11|1|6,373|75|138|90|509|–|
|42|qa|250|11|12|1|6,316|79|93|79|524|Nei|
|42|joint|264|30|9|0|4,844|80|93|78|519|Nei|
|43|base|254|20|17|5|6,750|82|123|91|523|–|
|43|qa|301|59|14|2|7,245|80|121|77|520|Nei|
|43|joint|290|57|15|4|4,802|82|108|93|530|Nei|
|44|base|244|38|14|2|6,029|77|121|95|519|–|
|44|qa|297|59|13|2|6,688|73|80|78|531|Nei|
|44|joint|288|53|14|2|4,797|80|95|91|521|Nei|

Samlet for tre frø på de samme nye oppgavene. Hvert emne har 384 svar.

|Modell|Aktør|Oppgitt aktør|Rekkefølge|Sted|Totalt av 1536|Hele par av 768|
|---|---|---|---|---|---|---|
|base|193|167|194|190|744|84|
|qa|189|279|191|189|848|129|
|joint|192|269|194|187|842|140|

### Beslutning

Ingen kandidat oppfyller kravene. Behold Micro 1.5. QA økte samlet treff fra 48,4 til 55,2 % og joint til 54,8 %. Gevinsten ligger i spørsmålet om aktøren er oppgitt. Her kan en enkel forskjell mellom «av» og tidsordet gi uttelling. På de tre andre emnene samlet fikk base 577 av 1152, QA 569 og joint 573. Vi har ikke påvist generell framgang i rolleforståelse eller tidsrekkefølge.

Joint reduserte gjennomsnittlig NLL fra 6,384 til 4,814 på de korte tekstene, men spørsmålstreff falt fra 42 av 72 til 38 for joint og 39 for QA. På negasjon falt 382 av 480 til 296 for joint og 294 for QA. Frøene er gjentakelser på samme materiale. Det er bare 12 uavhengig skrevne teksteksempler, og resultatene gir ikke grunnlag for en bred språkkompetansevurdering.

### Modellfiler og videre arbeid

Hver pakke inneholder qa.pt og joint.pt som PyTorch-vekter, 1.5-vektene i old/varied.pt, konfigurasjon, tokenisering og micro5.json. Bruk modellkoden fra commit 368f76085defa5ca5f13fa1497e57ea6e69dce5e i samme repo. Filene er forsøksvekter. De er ikke en ferdig apptjeneste. GitHub oppgir utløp 12. februar 2027. Automatisk omkjøring av den opprinnelige arbeidsflyten krever også at eldre treningsartefakter er tilgjengelige.

- [micro5-42](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49257815736/artifacts/16736957645)
- [micro5-43](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49257815736/artifacts/16735034811)
- [micro5-44](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49257815736/artifacts/16735559357)

Neste treningspakke bør prøve mer repetisjon av negasjon og grupper ved samme totale antall steg, og en kontroll med bare repetisjon. Bruk varierte spørsmål, eksempler der «av» inngår i et stedsledd uten aktør, og nye korte tekster med fasit før trening. Evaluer på nytt materiale før modellbytte.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.0|Nytt treningsmateriale og to finjusteringer av alle modellvekter|Fire nye kodetester, seks nye vektsett, tre gjentatte 1.5-kontroller|Kun treningsløp i PR #5|Nei|

## 5.1 – Repetisjon og overføring til nye tekster

[Trening](micro51/run.py) · [Kjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49262830988)

Alle tre opplegg starter på nytt fra 1.5 og oppdaterer alle parametere med samme mål som QA. Vi bruker 192 steg med 20 oppgaver, ti ja og ti nei, per steg. Læringsrate 0,0001. Hvert frø bruker samme uttrekk i de delte repetisjonsplassene.

- Repeat bruker bare treningsmaterialet fra 1.5.
- Mix bruker 12 gamle og åtte fra 5.0 per steg. Sammenlignet med QA øker andelen repetisjon fra 20 til 60 % og antall gjennomganger av de nye oppgavene faller fra to til én.
- Varied erstatter to av de åtte med nye oppgaver om blant annet negasjon, grupper og tid. Hvert frø trekker 192 av 256 nye par uten tilbakelegging.

Før trening kontrolleres sjekksummene for 1.5 og begge 5.0-modellene og alle tidligere enkeltsvar gjenskapes. Vi legger til 12 korte tekster med to spørsmål hver. Dette er en liten, balansert prøve. Nye og gamle spørsmål kontrolleres for eksakt overlapp med treningsoppgavene. Kravene fra 5.0 beholdes per frø, med tilleggskrav om minst like mange riktige som 1.5 på de 24 nye spørsmålene. De eldre prøvene er brukt i utviklingen og skal tolkes som regresjonsprøver.

Tre frø samlet. Tekst 1 og 2 er de korte prøvene fra henholdsvis 5.0 og 5.1. Samme spørsmål gjentas for hvert frø.

|Modell|Tid /480|Negasjon /480|Grupper /480|Roller /3072|5.0 /1536|Par /768|Tekst 1 /72|Tekst 2 /72|
|---|---|---|---|---|---|---|---|---|
|base|234|382|276|1551|744|84|42|39|
|qa|232|294|234|1575|848|129|39|42|
|joint|242|296|262|1570|842|140|38|36|
|repeat|236|362|246|1535|742|112|39|33|
|mix|231|300|240|1532|797|108|30|36|
|varied|240|303|242|1549|794|131|31|38|

Negasjon per frø (42, 43, 44) var 138/123/121 for base, 142/124/96 for repeat, 106/115/79 for mix og 84/122/97 for varied. Alle nye opplegg bryter dermed kravet om høyst åtte tapte treff per frø. Behold 1.5. Mix hentet inn seks negasjonstreff mot QA, men mistet 51 på 5.0-prøven. Selv ren repetisjon ga tilbakegang ved frø 44. Dette forsøket isolerer ikke årsaken.

- [micro51-43](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49262830988/artifacts/16739023039)
- [micro51-42](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49262830988/artifacts/16738748885)
- [micro51-44](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49262830988/artifacts/16738697274)

Neste forsøk bør måle når tilbakegangen begynner på en separat valideringsbank, prøve lavere læringsrate og sammenligne med låste nedre lag. Hold sluttprøven utenfor valg av stoppunkt.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.1|Tre opplegg, 256 nye treningspar og 12 nye lesetekster|Ni nye vektsett og kontroll mot 1.5 og 5.0|Kun treningsløp i PR #5|Nei|

## 5.2 – Lavere læringsrate, låste lag og tidlig stopp

[Treningskode](micro52/run.py)

Vi starter fra 1.5 og bruker samme rekkefølge som mix i 5.1. Høy rate er 0,0001 og lav er 0,00003. Full oppdaterer hele modellen. Lock låser tokenvektorene og første halvdel av transformatorlagene, minst ett lag. Koden kontrollerer at de låste parameterne står uendret.

Etter hvert 24. steg måler vi negasjon, grupper, rekkefølge og aktør på 64 valideringsspørsmål hver. Tap på fire eller flere treff mot 1.5 på ett område stopper forsøket. Vi lagrer bare strengt bedre totalskår innenfor grensen. Tre målinger uten ny topp eller 192 steg avslutter også treningen. Steg null betyr at startvektene beholdes. Det kan oppstå tap mellom målepunktene og ved overføring til andre tekster.

Alle fire stoppunkter velges før evaluering. Sluttprøven består av 256 nye spørsmål i de fire kategoriene med andre navn og formuleringer. Parene har motsatte svar. Ordvalg og setningsmønstre kan fortsatt ligne treningen. Vi bruker kravene fra 5.1 og krever i tillegg bedre treff og flere hele par på den nye sluttprøven enn for 1.5 per frø. Vi sammenligner de valgte vektene, ikke like mange oppdateringer.

[Kjøring og vekter](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49263592790)

Valgt steg / siste steg for hvert frø. Resten summerer tre kjøringer på samme materiale.

|Variant|42|43|44|Negasjon /480|5.0 /1536|5.0 par /768|Korttekst /144|Slutt /768|Sluttpar /384|
|---|---|---|---|---|---|---|---|---|---|
|base|0/0|0/0|0/0|382|744|84|81|373|80|
|fullhigh|120/192|24/72|144/192|284|804|100|73|403|97|
|fulllow|0/24|72/144|192/192|345|773|88|78|376|85|
|lockhigh|0/24|0/24|192/192|345|754|94|77|378|83|
|locklow|0/72|48/72|0/72|383|742|80|82|373|82|

Ingen kandidat oppfyller kravene. Seks av tolv forsøk beholdt startvektene. Fullhigh ga 30 flere treff på sluttprøven, men tapte 98 på den eldre negasjonsprøven. Med frø 42 ble steg 120 valgt selv om gammel negasjon da falt fra 138 til 96. Valideringen dekket ikke denne tilbakegangen. Locklow beholdt startvektene i to av tre forsøk og ga uendret samlet sluttresultat. Dette dokumenterer ikke bedre læring.

Behold 1.5. Neste forsøk bør prøve validering med både direkte og omvendte spørsmål om samme utsagn og skille effekten av spørsmålstype fra ordvalg. Kontroller om validering varsler tap på tidligere oppgaver før mer omfattende trening.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.2|To læringsrater, låste lag og automatisk stopp|12 forsøk, tre vellykkede jobber og adskilt sluttprøve|Kun treningsløp i PR #5|Nei|

## 5.3 – Varsler valideringen om tap av negasjonsforståelse?

[Kode](micro53/run.py)

Vi gjentar full trening med begge læringsrater fra 5.2 og samme mix som i 5.1. Alle seks løp fortsetter i 192 steg for å observere hva som skjer etter et mulig varsel. Ingen vekter velges for bruk. Ved steg 0, 24, …, 192 undersøkes fire spørsmål om hvert av 64 utsagn. Utsagnet holdes fast mens spørsmålet bruker «sant», «usant», «riktig» eller «feil». De to omvendte formene krever motsatt svar. Vi tester også sammenlagt treff for hvert ordpar.

Et varsel krever fall på mer enn fem prosentpoeng fra start, minst fire treff av 64 eller sju av 128. Vi spør om kontrollen ved ett målepunkt varsler at resultatet ved neste ligger mer enn fem prosentpoeng under start. Vi måler både mot den tidligere negasjonsprøven og mot 128 nye spørsmål om åtte andre personer og fire andre verb. Den nye prøven deler «riktig/feil» med to av kontrollene. Ingen kontroll bruker fasit fra resultatprøvene til trening eller valg av stoppunkt.

Hvert løp gir åtte overganger. Første overgang kan aldri varsles fra start. Vedvarende tap kan gi flere treff for samme hendelse. Dette måler risiko for lav skår, ikke nødvendigvis første gang ferdigheten svekkes. De 48 observasjonene er avhengige. Sammenligningen med 5.2 gjelder negasjonsdelen alene.

[Rapporter fra alle løp](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49264498187)

|Prøve|Kontroll|Varslet tap|Oversett tap|Falsk alarm|Riktig stille|Første tap varslet|
|---|---|---|---|---|---|---|
|Tidligere|sant|0|29|0|19|0/6|
|Tidligere|usant|3|26|1|18|0/6|
|Tidligere|riktig|12|17|3|16|2/6|
|Tidligere|feil|11|18|4|15|2/6|
|Tidligere|sant + usant|0|29|0|19|0/6|
|Tidligere|riktig + feil|13|16|3|16|3/6|
|Ny|sant|0|9|0|39|0/3|
|Ny|usant|1|8|3|36|1/3|
|Ny|riktig|0|9|15|24|0/3|
|Ny|feil|2|7|13|26|2/3|
|Ny|sant + usant|0|9|0|39|0/3|
|Ny|riktig + feil|1|8|15|24|1/3|

Tallene er også beregnet direkte fra de lagrede måleseriene og kontrollert mot opptellingen fra treningskoden. «Riktig + feil» varslet første tap i tre av seks løp på tidligere prøve, men bare ett av tre på den nye. Der ga 15 av 16 varsler falsk alarm. «Sant» varslet aldri. Ingen av kontrollene anbefales som eneste stoppregel. Behold 1.5. Neste pakke bør skille tap som allerede har oppstått fra kommende tap og måle om en lagret modell kan gjenopprettes ved bekreftet tilbakegang. Bruk flere ulike setningsmønstre og en egen urørt sluttprøve.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.3|Fire spørsmålsformer og to kombinasjoner|Seks hele treningsløp, 48 overganger og to resultatprøver|Kun diagnose i PR #5|Nei|

## 5.4 – Gjenoppretting ved bekreftet tap

[Kode](micro54/run.py)

Vi bruker mix fra 5.1 og begge læringsrater fra 5.2 med alle lag åpne. Tre valideringsbanker fra 5.3 har 128 spørsmål hver. Den tidligere kontrastprøven er nå en del av valideringen. Vi sammenligner mot start ved hvert 24. steg. Tap av minst sju riktige i samme bank ved to påfølgende målinger utløser retur til siste målepunkt der alle bankene lå innenfor grensen. Steg null er tillatt. Uten bekreftelse brukes sluttvektene.

Ved hvert trygt målepunkt byttes lagringsfilen atomisk. Den inneholder modell, AdamW-tilstand, PyTorch-generator, frø, steg og valideringsresultat. Treningsrekkefølgen kan gjenskapes med frøet. Vi laster filen tilbake og kontrollerer generator, stegtall i lagrede optimeringstilstander og gjentatt valideringsskår. Videre trening etter gjenoppretting er ikke testet. En uavbrutt kontroll fortsetter til steg 192 med samme forløp frem til beslutningen.

Først etter begge beslutningene måles 256 spørsmål på nye norske maler for negasjon, gruppe, tid og fotografens rolle. Hver kategori har 32 kontrastpar. Vi sammenligner med 1.5 og uavbrutt trening på både den nye prøven og de gamle kontrollene. Behold kravene fra 5.1 og krev i tillegg flere treff og hele par enn 1.5 på den nye prøven for hvert frø. Det er en avgrenset ja/nei-prøve.

[Kjøring og lagrede tilstander](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49265396874)

Tabellen viser bekreftelsessteg og valgt steg. Strek betyr ingen bekreftelse.

|Frø|Høy rate|Lav rate|
|---|---|---|
|42|48 → 0|192 → 144|
|43|72 → 0|144 → 96|
|44|– → 192|48 → 0|

Samlet over tre frø. De samme oppgavene gjentas.

|Variant|Tid /480|Negasjon /480|Gruppe /480|Roller /3072|5.0 /1536|Korttekst /144|Ny /768|Hele par /384|
|---|---|---|---|---|---|---|---|---|
|base|234|382|276|1551|744|81|372|87|
|highend|231|300|240|1532|797|66|402|107|
|high|235|340|258|1538|760|80|394|102|
|lowend|232|325|256|1535|796|77|400|99|
|low|232|343|261|1569|745|80|378|86|

Endelsen end betyr uavbrutt trening. Fem av seks løp gikk tilbake, tre helt til 1.5. Mot uavbrutt trening fikk høy rate 40 flere treff på gammel negasjon og åtte færre på ny prøve. Lav rate fikk 18 flere på negasjon og 22 færre på ny prøve. Begge mistet fortsatt mer enn fem prosentpoeng på negasjon mot 1.5. Ingen godkjennes. Neste steg er å verifisere gjenopptak med samme neste treningssteg som kontrollen og teste om redusert læringsrate etter retur kan bevare mer av fremgangen.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.4|Automatisk lagring og retur ved bekreftet tap|Seks løp med kontroll, tre vellykkede jobber|Kun forsøk i PR #5|Nei|

## 5.5 – Fortsette fra lagret tilstand

[Kode](micro55/run.py)

Vi bruker de fem faktiske returpunktene fra 5.4. Fra 1.5 gjenskaper vi uavbrutt trening til og med første steg etter hvert lagringspunkt. Deretter laster vi lagringen fra 5.4, utfører samme steg og krever eksakt likhet for modell, AdamW og PyTorch-generator. Før forsøket med lavere rate laster vi tilstanden på nytt. Alle gjenstående oppgaver kjøres i opprinnelig rekkefølge frem til steg 192 med en fjerdedel av opprinnelig rate. Ingen ny retur tillates. Utkastede steg må kjøres på nytt og øker beregningskostnaden.

High og low er retur uten videre trening. End er uavbrutt kontroll. Slow er videre trening med henholdsvis 0,000025 og 0,0000075. Høy rate ved frø 44 utløste ingen retur og bruker uavbrutt resultat i alle tre kolonner. Ved retur til null er AdamW-tilstanden tom. Bare to løp tester derfor bevaring av opparbeidede momenter.

Vi gjentar alle tidligere oppgaver fra 5.4 og krever identiske treff per oppgave for kontrollvektene. En ny prøve med fire maler og 256 spørsmål om negasjon, grupper, tid og fotografens rolle holdes utenfor treningen. Hvert par har motsatt fasit. Behold 5.4-kravene og krev flere treff og hele par enn 1.5 per frø på den nye prøven før bytte. Ett sluttpunkt viser ikke om læringen varer gjennom senere trening.

[Kjøring og lagrede vekter](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49266729164)

Tre frø samlet på samme testsett.

|Variant|Negasjon /480|Gruppe /480|5.0 /1536|Korttekst /144|5.4 /768|5.5 /768|5.5 par /384|
|---|---|---|---|---|---|---|---|
|base|382|276|744|81|372|369|48|
|highend|300|240|797|66|402|421|77|
|high|340|258|760|80|394|386|58|
|highslow|317|247|786|82|401|408|75|
|lowend|325|256|796|77|400|397|73|
|low|343|261|745|80|378|388|65|
|lowslow|354|265|752|76|376|385|63|

### Avvik ved rekonstruksjon

[Første kjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49266290244) feilet kravet om eksakt reproduksjon i to løp. Den utvidede kontrollen skiller mellom lokal lagring og rekonstruksjon på tvers av kjøringer. Ved alle fem punkter ga lokal lagring og innlasting identisk neste steg med uavbrutt trening. De faktiske lagringene fra 5.4 ble også lest tilbake eksakt og ga samme steg ved gjentatt innlasting. Ved steg 144 og 96 (lav rate, frø 42 og 43) var nylig rekonstruerte vekter og AdamW-tilstand allerede forskjellige fra 5.4 før neste steg. Generatoren var lik. Bare de tre returene til null ga identisk neste steg på tvers av kjøringer. Årsak og størrelse på avviket er uavklart. Kontrollvektene gjenskapte tidligere treff.

Highslow vant 22 treff mot high på ny prøve og tapte 23 på negasjon. Lowslow vant 11 på negasjon mot low, men tapte tre på ny prøve. Begge ligger mer enn fem prosentpoeng under 1.5 på negasjon. Behold 1.5. Neste pakke bør tallfeste avvik i vekter og svarskår og teste deterministisk kjøring med én CPU-tråd før videre sammenligning.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.5|Gjenopptak med kvart rate|Fem lokale kontroller bestått, to rekonstruksjonsavvik|Kun forsøk i PR #5|Nei|

## 5.6 – Reproduserbarhet og konsekvenser for svar

[Kode](micro56/run.py) · [Kjøring](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49268593834)

Vi gjenskaper lav rate fra 5.4 med samme 1.5-vekter, frø og treningsrekkefølge. For 42 og 43 bruker vi de to omstridte lagringspunktene. For 44 ble starttilstanden valgt, så vi sammenligner i stedet med kontrollen etter 192 steg. Hvert frø kjøres to ganger i separate prosesser med én CPU-tråd og deterministiske PyTorch-algoritmer på samme maskin. En tredje prosess bruker to tråder og standardalgoritmer. Vi varierer dermed to innstillinger samtidig. Vi tester ikke reproduksjon av det nye oppsettet på tvers av maskiner.

Eksakt repetisjon krever like modellverdier, AdamW-tilstand og PyTorch-generator. Alle svar beregnes på én tråd. Vi teller endrede parametere, største absoluttavvik og kvadratisk middelavvik (RMS) i vektene, største avvik i skår for Ja eller Nei og antall endrede svar på tidligere prøver fra 5.0. Dette er gjentatte tester på kjent materiale. Ingen nye vekter velges.

|Frø|Steg|Sammenligning|Endrede vekter|Maks vekt|RMS|Maks svarskåravvik|Endrede svar|
|---|---|---|---|---|---|---|---|
|42|144|repeat|0|0|0|0|0|
|42|144|threads|424320|7.200e-5|2.254e-7|4.768e-6|0|
|42|144|historical|499645|1.670e-4|4.186e-7|1.144e-5|0|
|42|144|single|486434|1.179e-4|3.458e-7|1.049e-5|0|
|43|96|repeat|0|0|0|0|0|
|43|96|threads|433782|6.783e-5|2.658e-7|7.629e-6|0|
|43|96|historical|0|0|0|0|0|
|43|96|single|433782|6.783e-5|2.658e-7|7.629e-6|0|
|44|192|repeat|0|0|0|0|0|
|44|192|threads|449583|9.404e-5|3.186e-7|3.815e-6|0|
|44|192|historical|0|0|0|0|0|
|44|192|single|449583|9.404e-5|3.186e-7|3.815e-6|0|

Repeat sammenligner de to enkelttrådede kjøringene, threads sammenligner de to nye oppsettene, historical sammenligner 5.4 med to tråder og single sammenligner 5.4 med én tråd. Hver sammenligning omfatter 875264 parameterverdier og 2040 svar. Alle tre repeat-kontrollene var eksakte også for AdamW og generator. Med to tråder var avviket mot 5.4 målbart ved steg 144, men ikke ved 96 eller 192. Ingen forskjell endret svar i denne prøven. Årsaken til avvikene i 5.5 er fortsatt uavklart.

På negasjonsprøven fikk 1.5 samlet 382 av 480. Både 5.4 ved de valgte stegene og de to nye oppsettene fikk 316. For direkte spørsmål med positivt og negativt utsagn gikk treff fra 92 og 108 til 84 og 92. For omvendte spørsmål gikk treff fra 75 og 107 til 74 og 66. Hele 41 av 66 tapte nettotreff gjelder dermed omvendte spørsmål med «ikke». Vi har lokalisert mye av tilbakegangen, men ikke vist hva som forårsaker den.

Behold 1.5 og bruk én tråd med deterministiske algoritmer som kontroll. Neste pakke bør sammenligne balansert trening på alle fire kombinasjoner av spørsmål og utsagn mot ellers identisk trening. Bruk samme antall steg per frø og nye spørsmålsformer i sluttprøven.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.6|Prosesskontroll og måling av vekt- og svaravvik|Ni treningsløp, tre eksakte repetisjoner|Kun diagnose i PR #5|Nei|

## 5.7 – Direkte og omvendte spørsmål

[Treningskode og datakontroller](micro57/run.py)

Vi starter fra 1.5 og trener alle vekter i 192 steg med 20 spørsmål per steg, rate 0,00003, én CPU-tråd og deterministiske algoritmer. Mix gjentar treningsopplegget fra 5.1 med denne raten. Direct og four erstatter de fire første oppgavene per steg med samme to utsagn, ett positivt og ett negativt, hver med to spørsmål. Direct bruker to direkte spørsmål. Four bruker ett direkte og ett omvendt per utsagn. Resten av treningen er lik og kan inneholde omvendte spørsmål i begge varianter. Kontrollene sjekker tekstoverlapp, rekkefølge, antall og svarbalanse.

På sluttprøven får hver modell 64 grupper med fire spørsmål. Nye navn, verb, setningsmaler og formuleringer som «Er det galt» og «Er det uriktig» prøver overføring. Ett eneste feil svar underkjenner gruppen. Vi krever at four slår direct i hele grupper og samlet treff per frø, uten tap mot direct på eldre negasjon. For modellbytte gjelder også kravene fra 5.1. Det er ingen automatisk utrulling.

[Modellfiler og resultater](https://github.com/AHA-EchoNet/AHA-AI/actions/runs/49270108347)

Samlet over tre frø på samme oppgaver. Kolonnene D og O viser direkte og omvendte spørsmål med positivt (+) og negativt (−) utsagn, hver av 192.

|Variant|D+|D−|O+|O−|Ny /768|Hele /192|Eldre negasjon /480|Eldre O− /120|5.0 /1536|Korttekst /144|
|---|---|---|---|---|---|---|---|---|---|---|
|base|116|103|138|145|502|33|382|107|744|81|
|mix|133|122|125|137|517|35|325|74|796|77|
|direct|128|139|129|117|513|35|347|77|780|76|
|four|126|125|118|127|496|27|329|72|784|81|

På ny O− fikk four ti flere riktige enn direct. På tidligere O− falt treff fra 77 til 72. Four løste færre hele grupper ved hvert frø (10 mot 12, 11 mot 14 og 6 mot 9), og samlet treff falt også ved alle tre. Ingen kandidat oppfyller kravene. Behold 1.5. Forsøket viser ikke at balansering alene gir bedre overføring. Neste forsøk bør holde setning og navn fast mens bare spørsmålsuttrykket byttes, og måle om modellen faktisk snur svaret når betydningen snus. Skill mellom det å endre svar og å ha begge svar riktige.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|5.7|Balansert trening og to kontroller|Ni treningsløp og tre vellykkede jobber|Kun forsøk i PR #5|Nei|

## 6.0 – Egenproduserte norske fagtekster

[Inventarverktøy](micro6/inventory.py) · [Stikkprøve med filstier og kontrollsummer](micro6/sample.json)

History Go har [Fagverket](https://github.com/Paradispartiet/History-Go/blob/main/data/fagverk/fagverk_registry.json) med 19 registrerte fag og 191 kapitteloppføringer. Religion har ingen registrerte kapitler i denne versjonen. [Stedsmanifestet](https://github.com/Paradispartiet/History-Go/blob/main/data/places/manifest.json) har 1552 unike filstier. Disse inngår ikke i ordtellingen. Psyko oppgir History Go som kilde og må kontrolleres for overlapp før separat import. Språklister, Skrivekunstakademiet og quizbanker er ikke opptalt her.

Vi leste første kapittel i hvert fag med innhold og valgte første modul eller innebygde seksjoner. 15 modulfiler og tre kapitler ga 176 distinkte avsnitt med 6982 mellomromsdelte ord. Ingen identiske avsnitt etter normalisering. 124 avsnitt hadde en ikke-tom kobling i paragraphClaimIds. De andre 52 må sjekkes for andre kildeformater. Koblingene er ikke verifisert mot selve kildene. Utvalget er ikke tilfeldig og bør ikke brukes til å anslå total ordmengde.

Kjør python3 intelligence/micro6/inventory.py /sti/til/History-Go fra AHA-AI. Bruk --all for å forsøke hele registeret. Kun stikkprøven er kjørt. Kontrollsum gjelder filinnhold uten avsluttende blanktegn. Verktøyet leser sections[].paragraphs og skriver bare inventar. Det stopper ved ukjent struktur. Fulltekst er ikke kopiert til AHA-AI.

Prosjekteier opplyser at det finnes omfattende egenproduksjon. Skill egen fagprosa fra innfelte sitater, tredjepartstekst og private opplysninger før trening. Brukskategori per fil er foreløpig review. Første treningsutvalg skal bevare fag, kapittel, avsnitt, kilde og versjon. Hold samme tema og gjenbrukte avsnitt samlet på én side av trenings- og testskillet. Behold tidligere språkprøver og mål forståelse på hele utelatte kapitler. Avgjør behovet for større modell etter en sammenlignbar pilot.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|6.0 første del|Inventar for to lagringsformer|18 fag, kontrollert opptelling og sperret trening|Kun PR #5|Nei|

## 6.1 – Full opptelling av registrerte fagavsnitt

[Register ved valgt revisjon](https://github.com/Paradispartiet/History-Go/blob/0729b78cd1cc468c5f4a7269ea32a57224430306/data/fagverk/fagverk_registry.json) · [Tall per fag](micro6/full.json) · [Kontrollkode](micro6/audit.py)

Alle 191 kapitteloppføringer er lest. 157 henviser til 497 modulfiler og 34 inneholder seksjonene direkte. Det gir 531 ulike tekstfiler i 18 fag med innhold. Religion står uten kapitler. To separate opptellinger av sections[].paragraphs ga 6029 forekomster, 6019 unike avsnitt og 379271 ord etter normalisering og fjerning av ti ekstra forekomster. Dette omfatter ikke ingress, begreper, oppgaver, separate artikler, stedskort eller andre tekstbanker.

4808 unike avsnitt har ikke-tom paragraphClaimIds ved første forekomst. Det gjenstår å verifisere koblinger mot påstander og kilder. 1211 mangler denne direkte koblingen. 562 har anførselstegn og seks har under tolv ord. Dette er signaler for gjennomgang. Anførselstegn viser ikke alene om teksten stammer fra andre. Ingen tekst er frigitt til trening i dette inventaret.

Film og TV har 122249 ord og historie 100888. Sammen utgjør de 58,8 %. Sammenlign en fagbalansert pilot med naturlig fordeling. Før datasplitt må fem tekster som forekommer på tvers av kapitler knytte berørte kapitler sammen. Kontroller også tematisk overlapp og nærduplikater. Tall per fag tilordner duplikater til første forekomst i registerrekkefølge.

Gjenta fra AHA-AI med History-Go på angitt revisjon ved å kjøre `python3 intelligence/micro6/audit.py /sti/til/History-Go 0729b78cd1cc468c5f4a7269ea32a57224430306`. Revisjonsargumentet er en etikett. Verktøyet sjekker ikke lokal Git-status. Digest gjelder sorterte SHA-256-verdier av normaliserte, unike avsnitt. Fullteksten er ikke overført til AHA-AI.

|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|6.1|Full opptelling og kvalitetsindikatorer|191 kapitteloppføringer, dobbel opptelling|Kun PR #5|Nei|

## 6.2 – Stedstekster og parallell redigering

[Opptelling](micro6/places.json) · [Første 15 kandidater](micro6/queue.json) · [Redaksjonell kontroll](micro6/editorial.py) · [Tester](micro6/test_places.py)

Samme revisjon som 6.1. Alle 1552 stedsfiler har ulike ID-er. Vi teller i rekkefølgen fagartikkel, ingress, beskrivelse, historiske sammendrag og popupDesc. Vi utelater historiske stikkord uten sammendrag. Avsnitt skilles på tomme linjer. Etter fjerning av ni gjentatte tekstblokker gjenstår 6626 blokker og 316357 ord. Sammen med Fagverkets 379271 ord gir det 695628 ord. Dette er en inventartelling før redigering. Alle 293 fagartikler har minst én kildeadresse, uten at innholdet er kontrollert mot kildene her.

Ingen hele stedstekstblokker var identiske med fagavsnitt. Én delte minst tolv sammenhengende ord med Fagverket. 226 blokker delte en slik sekvens med tidligere stedstekst. Delvise gjentakelser teller fortsatt med. Gruppér relaterte tekster og quiz før oppdeling i trenings- og prøvemateriale.

### To samtidige arbeidsløp

1. Rediger i kilderepositoriet. Bruk scan på en fersk utsjekk. Fem steder mangler tekst i feltene og 86 har under 60 ord før deduplisering. Grensen er en prioriteringshjelp, ingen lengdenorm. Undersøk hva som mangler av forklaring, konkrete eksempler, motforestillinger og kildegrunnlag. Behold korte presise tekster der de dekker emnet.
2. Rett før trening leses den valgte revisjonen på nytt. Bruk freeze med vurdering per steds-ID og kontrollsum av originalfilen. Krev redaksjonell gjennomgang, kilde- og rettighetskontroll, personvern, kontroll av overlapp og riktig delsett. Vurderinger fra eldre filinnhold faller bort ved endring. Oppbevar revisjon og manifest sammen med modellen. Senere endringer kan vurderes til neste runde. Prøvetekster holdes utenfor. Se forsøket i 6.4 nedenfor.


|Pakke|Implementert|Testet|Integrert|Publisert|
|---|---|---|---|---|
|6.2|Stedsinventar, redaksjonell kø og versjonskontroll|1552 filer, gjentatt opptelling og seks tester|Kun PR #5|Nei|

## Micro 6.4 – avgrenset leseforsøk

Fra intelligence med prosjektets modellmoduler på PYTHONPATH, PyTorch og
frozen/ som i semantic/study.py, kjør
`PYTHONPATH=.:${PYTHONPATH} python micro6/train_places.py /sti/History-Go review.json 42`.
Kjør testene fra micro6 med `python -m unittest`.

Lokal review.json inneholder revision (full Git-SHA), pairs og approvals.
De to siste er objekter med steds-ID som nøkkel. Ta med bare utvalgte steder i pairs.
Hvert par har field (f.eks. popupDesc), index (fra 0 etter pieces), yes og no
(to ulike spørsmål med henholdsvis ja og nei som fasit). Vurder begge faglig
mot avsnittet og unngå ledetråder. Bruk separate steder med nye formuleringer i test.
Hver vurdering har reviewer, split (train eller test), sha256 fra scan,
editorial, sources, rights, privacy og overlap satt til true etter kontroll,
samt pair_sha256 beregnet ved godkjenning med
`hashlib.sha256(json.dumps(pair, sort_keys=True).encode()).hexdigest()`.
Ikke regenerer godkjenninger automatisk ved endring.

Ett gjennomløp i minnet. Rapporten gir riktige enkeltsvar og antall par
med begge riktige før og etter. Ingen vekter overskrives. Kontrollen av
12-ordssekvenser fanger ikke opp all omskriving. Resultatene gjelder lesing
med synlig avsnitt og dokumenterer ikke generell forståelse eller lagret kunnskap.

## Micro 6.5 – innholdskartlegging

Kjør fra intelligence med Python 3.10+ og uendrede Git-utsjekker.
`python micro6/catalog.py /sti/History-Go /sti/AHA-EchoNet` skriver kun aggregater.
Revisjonene står i micro6/catalog.json. Kjør testene fra micro6 i Git-utsjekken.

Personkort omfatter desc og popupDesc. Quiz følger manifestets filer, sett,
fagpakker, mål og tre emnekart. Teller question med options, uten svar,
forklaringer og separate quizkort. distinct teller normalisert tekst (NFC,
mellomrom og bokstavstørrelse). distinct_words_sum summerer ord i disse
tekstene. Like spørsmål kan ha ulik kontekst. Språkstatus følger registeret.
Akademiet omfatter Markdown i fagmapper uten kildebevaring. Råtall inkluderer
Markdown-tegn og eventuelle gjentakelser. Ingen kontroll på tvers av banker,
ingen ny samlet ordsum eller treningsgodkjenning.

## Micro 6.6 – gjentakelser

Kjør `python micro6/overlap.py /sti/History-Go /sti/AHA-EchoNet` fra intelligence.
Rapporten overlap.json viser et inventar, ingen godkjenning for trening.
Fagverkets avsnitt, stedsfeltene fra places.fields, persontekster, spørsmål,
utvalgte Markdown-linjer uten blant annet overskrifter og tabellrader,
lokale betydninger og kildekontrollerte ordbetydninger telles i angitt rekkefølge.
Ord er sammenhengende bokstaver eller tall etter NFC og casefold. Bindestrek deler ord.
Dette avviker fra tidligere telling på mellomrom.

Hele gjentatte blokker telles under same eller other etter første forekomst.
Ellers trekkes unionen av treff på 12 sammenhengende ord fra tidligere blokker.
partial_other gjelder treff i tidligere banker og har prioritet over partial_same.
remaining er resten. Rekkefølgen påvirker fordelingen. subject_detail er en
separat spesifikasjon av subjects og skal ikke legges til totalen.
Metoden overser omskriving, interne gjentakelser i én blokk og korte fraser.
Faste faguttrykk kan gi treff. Bruk tallene til redaksjonell vurdering,
ikke automatisk sletting eller som mål på forståelse.

## Micro 6.7 – redaksjonell kø og leseprøve

Kjør `python micro6/review67.py /sti/History-Go` fra intelligence.
places viser [ord, id] med samme telling som scan. Null betyr tomme felt.
For hvert av de to fagene vises ti grupper sortert etter antall avsnitt
med samme sekvens på tolv ord. Flere vinduer i nøyaktig samme avsnittsgruppe
samles. Treff kan overlappe, og antall avsnitt skal ikke summeres.
Fil, seksjon, avsnitt og ordposisjon starter på null. Vurder gjentakelser
i kontekst før redigering.

held67.json inneholder foreslåtte testpar. Bruk dem i pairs med split test
etter vanlig kontroll mot valgt revisjon. Kontroller fasit på nytt ved endringer.
train_places avviser disse steds-ID-ene og normaliserte spørsmål i trening.
Omskrivinger og tidligere trening kontrolleres ikke av sperren. Seks par
gir en liten pilot. Motoren måler også uten avsnitt for å avdekke språklige ledetråder.

## Micro 7.0 – opptelling og pilot

Fra intelligence, med kildeversjonene i micro6/overlap70.json, kjør
`python micro6/overlap.py /sti/History-Go /sti/AHA-EchoNet`.
Samme metode som 6.6 gir 898 297 ord etter overlappskontroll, opp 8 071.
Opptelling på mellomrom i stedsfeltene ga 8 081 flere ord. Metodene
behandler blant annet bindestrek og frittstående tegn ulikt.

Kjør `python micro6/pilot70.py /sti/History-Go > review.json` lokalt.
Bruk en ny fil og behold tidligere vurderinger separat. Utkastet har
åtte treningspar og seks testpar. Alle godkjenninger er avslått som standard.
Gjennomgå hvert avsnitt med spørsmål, fasit, kilder og rettigheter som i 6.4.
Behold kontrollsummene. Bruk kontrollen uten avsnitt fra 6.7.
Teststedene er historiske, mens treningsstedene dekker flere fag.
Resultater på seks par kan ikke brukes til å anslå generell forståelse.
Ingen vekter er oppdatert. Kjør lokale tester fra micro6 med python -m unittest.

## Micro 7.1 – kontekstkontroll

Fra intelligence med Micro-koden fra 368f76085defa5ca5f13fa1497e57ea6e69dce5e
(knowledge og experiments/micro-1.0 på PYTHONPATH sammen med intelligence)
og tok.json fra micro-baseline, kjøring 49215564092, kan lengths71.json
gjenskapes med `python micro6/compact71.py /sti/History-Go frozen/tok.json`.
Lengdene inkluderer spørsmålsformat og lengste svar, uten siste prediksjonsmål.
Alle 28 tilpassede oppgaver passer i 128 posisjoner. Kun fire originaler passer.

Uten tokenizerargument produserer kommandoen en egen vurderingsfil for den korte
varianten. Alle godkjenninger er tomme eller false. Kontroller adapted mot valgt
kildeavsnitt og vurder begge fasiter på nytt. Kontrollsummen omfatter både
omskriving og spørsmål. Behold teststedene i test. Kjør som i 6.4 etter vurdering.
Resultater gjelder korte, bearbeidede tekster. Oppgavene har endret ordlyd og
vanskelighetsgrad og kan ikke måle forståelse av originalavsnittene.

## Micro 7.2 – forsøk med 256 posisjoner

Legg til `--extend-256` i kjøringen fra 6.4 etter godkjenning. Standard
er fortsatt 128. Nye posisjoner starter som uavhengige kopier av de første
128 radene før optimisatoren opprettes. Dermed har posisjon 0 og 128 samme
startverdi. Dette er en uprøvd initialisering for videre trening.

For å reprodusere results72.json fra micro6, bruk NumPy, SciPy, PYTHONPATH
med intelligence og knowledge fra samme versjoner som 7.1, og kjør
`OPENBLAS_NUM_THREADS=1 python reference72.py /sti/History-Go /sti/frozen`.
Bruk kun micro-baseline fra kjøring 49215564092. Referansen leser rå
tensorer med den spesifikke lagringsrekkefølgen i disse tre filene.
Den er ikke sammenlignet numerisk med PyTorch. Ingen trening eller lagring
av vekter. train og test er opprinnelige avsnitt fra 7.0. control er de
samme testspørsmålene uten avsnitt. unchanged teller originale oppgaver
med identiske logiter ved begge lengder i referansen. I tillegg sjekkes
syntetiske lengder 1, 64, 127, 128 og endelige verdier ved 256.
Alle variantene valgte ja på alle spørsmål med tekst. Seks av tolv riktige
ved konstant ja viser ingen påvist leseforståelse.
