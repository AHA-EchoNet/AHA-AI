# Skrivemotor – samordning 26. desember 2026

Status: utviklingsbeslutning, ikke produksjonsgodkjenning. Inventar på ecc2c9b86634819959a244a715e8245dc95fa612.

- Eksisterende 3.7 er likt tokenbudsjett, ikke større modell. Behold versjonsnavnet. Seks forsøksmodeller, tre frø, 0/48 ankre. Se ../experiments/micro-1.0/WRITING_LANGUAGE_WARMUP_3_7.md.
- Academy 16.0 er en separat tegnmodell (28 105 parametere), 4971 train / 261 val, 294 testdokumenter. 38,73 % neste tegn mot hybrid 14.8 53,58 %. Ikke en ferdig skrivemodell. Se ../experiments/insight-bridge/ACADEMY_LM_16_0.md. Tidligere rapport om 10 millioner parametere er ikke verifisert i denne gjennomgangen.
- Behold 88 syntetiske skriveøvelser (64 train, 24 tidligere undersøkte evalueringsoppgaver). Ingen av disse skal kalles blind holdout i nye forsøk.
- Følg INSIGHT_ENGINE_INTEGRATION_PLAN.md. AHA-AI eier modell og læring; EchoNet eier kilde-, innsikts- og brukerstruktur; Skrivekunstakademiet eier metoder; Skrivemotor anvender dem. Ikke bygg ny parallell import eller reviewer.
- Neste port: uavhengig redaksjonell prøve før nytt treningsvalg. Gjenbruk eksisterende korpus- og overlappsrevisjon i #5. Frys kildeidentitet, rettigheter, modellversjon og rubrikk. Vurder mening, kildetrohet, språkflyt, anker og usikkerhet; to uavhengige vurderere og tredje ved uenighet. Hold Tidevann skjermet som negativ kontroll. Ingen råtekster i Git.
- Større modellkapasitet kan undersøkes etter denne porten under nytt versjonsnavn. Ingen produksjonsaktivering, ingen merge av samlet PR #3, ingen endring av EchoNet PR #1676 i denne puljen.
- Dot-historikk er ikke fullstendig tilgjengelig; Git-inventaret er autoritativt for hva som er integrert på dette hodet. Samordne nye commits før neste endring.

## Academy 16.1 – felles evalueringsport (plan, ikke testresultat)

- Referanser: 14.8 hybrid og 16.0 tegnmodell for tegnprediksjon; Micro 3.7 for redaksjonelle oppgaver. Ikke sammenlign tokenperpleksitet direkte med biter per tegn. 14.8 nevral alene: 40,27 %; 16.0: 38,73 %. Det tidligere testsettet for 16.0 var kjent før treningen ble forlenget, og er derfor ikke en ny blind prøve.
- Gjenbruk #5 for kilde- og overlappskontroll. Frys 48 nye oppgave-ID-er før generering: 12 faktasammendrag, 12 omskrivinger, 12 sammenhengende avsnitt, 12 kildekonflikt/usikkerhet. Fordelingen er et forslag; ingen oppgaver er ennå godkjent eller frosset. Tidevann holdes separat og skjermet.
- Frys modellhash, dekodingsinnstillinger, kildehash, rettighetsstatus og rubrikk før kjøring. Registrer tomme svar som feil; ingen utelatelse eller ny generering etter vurdering. Samme oppgaver og tilgjengelige kilder for alle sammenlignbare modeller.
- Rubrikk 0–2 per dimensjon: mening, kildetrohet, språkflyt, bevart anker, kalibrert usikkerhet. 0 = vesentlig svikt, 1 = delvis, 2 = tilfredsstillende. To uavhengige blindede vurderere; tredje ved uenighet. Rapporter hver dimensjon, tomme svar, kildefeil og uenighet separat. Ingen produksjonsgodkjenning ved alvorlige kildefeil. Ikke velg treningsoppsett på denne prøven og kall samme prøve blind senere.
- Publiser kun aggregerte målinger, metode, kode og tillatte modellartefakter etter memoriseringskontroll. Råtekster, skjermede oppgaver og individuelle svar holdes utenfor Git. Ingen ny modell eller parallell reviewer i denne puljen.

## Samordning etter nye commits (26. desember)

På `9be365bdfeb5d7d507e5e12242f692f62e4d98aa` har fellesløpet videreført evalueringen som Skrivemotor 3.8. Protokollen i `WRITING_EDITORIAL_EVALUATION_3_8.md` erstatter den foreløpige fordelingen og poengskalaen ovenfor: 48 oppgaver, seks i hver av åtte eksisterende kategorier, fem dimensjoner på 0–4 og separat anker- og kritisk-avvikskontroll. Ingen egen Academy-variant av prøven. Bruk #5-overlappsrevisjonen og uavhengige oppgaveforfattere; foreløpig ingen frosset prøve.

Kapasitetsforsøk 3.9 er gjennomført på syntetiske data: 165 632 mot 924 416 parametere, to frø og 160 oppdateringer per arm. Den større modellen hadde høyere utviklingsperpleksitet ved dette budsjettet. 3.10 utvider eksisterende forsøk til 500, 1000 og 2000 oppdateringer; GitHub-kjøringen 51943554609 var køet ved gjennomgangen. Ikke start en parallell kapasitetsserie. Separat fra Academy 16.0-tegnmodellen.

Den eksisterende 3.8-aggregatoren registrerer nå blanke svar, avståelser og uregistrerte svar separat. Se protokollen for detaljer. Dette er teknisk evalueringsstøtte, ikke test av språkkompetanse. Ingen råtekst, skjermet oppgave, individuelle svar eller nye modellvekter i denne endringen.
