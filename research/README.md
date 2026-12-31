# AHA Research – forskningskontrakt v1

AHA Research er et tverrgående forskningsregister og en forskningsfunksjon for hele appuniverset. Registeret skal koordinere undersøkelser, ikke kopiere appenes operative databaser. Dette er en avgrenset pilot i AHA-AI, ikke en beslutning om permanent plassering.

## Arbeidsflyt
1. Registrer problemstilling, ansvar, forskningsdesign og forventet datagrunnlag før analyse.
2. Lås dataversjon, utvalg, inklusjonsregler og analysemetode. Registrer avvik og versjoner.
3. Skill original empirisk forskning, sekundæranalyse, simulering, kunnskapsoversikt og teoretisk arbeid. Rene produktkontroller og innholdsproduksjon er ikke automatisk forskning.
4. Dokumenter kode, data, resultater, usikkerhet og begrensninger. Ikke presenter simuleringer som observasjoner av virkeligheten.
5. Gjennomfør metode- og kildekontroll; AI-kontroll er ikke uavhengig fagfellevurdering.
6. Opprett en redaksjonell kandidat først når resultatene er dokumentert og rettigheter, personvern og publiseringsgrunnlag er avklart. Publisering krever redaksjonell godkjenning.
7. Oppdater registeret med publikasjonens URL, rapportversjon og eventuelle rettelser. Verifiserte påstander kan tilbys AHA Knowledge med proveniens.

## Grensesnitt
- Appene leverer referanser til versjonerte datasett, ikke personlige rådata.
- AHA Research eier forsknings-ID, protokoll, analyse, resultat og publikasjonsreferanser.
- Paradisavisa formidler forskningsfunn journalistisk og lenker til underliggende rapport.
- AHA Avisa er en fremtidig avis for nyheter fra folks egne AHA-agenter. Den er utenfor denne piloten.
- Politisk bestilt forskning skal opplyse om interessekonflikter og skille empiriske funn fra normative anbefalinger.
- Ingen automatiske appskriv, synkronisering, persondataimport eller publisering aktiveres av denne piloten.

## Status
Elleve prosjekter er registrert. AHA-0009 har ferdigstilt et [redaksjonelt manus v1.1](studies/AHA-0009/paradisavisa-article.md) basert på en eksplorativ litteraturkartlegging av helseutfall ved vegetarisk og vegansk kost. Uttømmende systematisk gjennomgang er ikke utført; [artikkelen](https://paradispartiet.github.io/Paradisavisa/artikler/2026-12-27-hva-skjer-med-kroppen-nar-kjottet-forsvinner.html) ble publisert 27. desember 2026 uten uavhengig medisinsk vurdering. AHA-0002 har en eksplorativ, ikke fagfellevurdert kataloganalyse med låst datagrunnlag og redaksjonelt utkast; hele bydelssammenligningen og godkjenning gjenstår. AHA-0010 registrerer det pågående programmet Kunstens samfunnsanalyse med fire allerede publiserte teoretiske analyser, uten å påstå utførte feltmålinger. AHA-0011 er en eksplorativ modellundersøkelse av FootballManagers formasjonsmotor med 46 systemer og 2 070 retningsbestemte modellberegninger. [Rapport](studies/AHA-0011/report.md); den gir ikke evidens for virkelige kampresultater (AHA-0004). AHA-0001 har nå en [metodepilot for menyprisforskning](studies/AHA-0001/report.md) basert på tre restauranter og historiske, ikke-aktiverte kandidatobservasjoner; ingen nordisk prisindeks er estimert. AHA-0005 har en [syntetisk ulikhetspilot](studies/AHA-0005/report.md): tre 30-dagers scenarioer på kandidatmotoren, med kontant-Gini og betalingsrestanser. Pilotens [v0.2](studies/AHA-0005/v0.2/report.md) undersøker utdannings- og jobbkapasitet i fire 90-dagers forløp med separat behovsdiagnostikk. [v0.3](studies/AHA-0005/v0.3/report.md) undersøker likviditetsbegrenset offentlig støtte, skatt og modellforbruk gjennom én måned. [v0.4](studies/AHA-0005/v0.4/report.md) isolerer kontorekkefølgeeffekt i støttemotoren og en proporsjonal forskningskandidat over alle 24 permutasjoner. [v0.5](studies/AHA-0005/v0.5/report.md) følger fordelingsreglene gjennom 90 dager med faktisk kalender- og husholdningsoppgjør; likere fordeling mellom like aktører, men samme samlede betalingsrestanser. Ingen eksterne samfunnsdata. Øvrige undersøkelser er forslag.

Se [forskningsregister](projects.json), [protokoller](protocols/v1.md) og [første delstudie](studies/AHA-0002/report.md).

## Lesetilgang fra appene

Portalen på <https://aha-research.onrender.com/> gir hver app en filtrert visning. Bruk URL-parameteren `app` med nøyaktig appnavn fra registeret, eller `project` med stabil forsknings-ID. Eksempler:

- HistoryGo: <https://aha-research.onrender.com/?app=HistoryGo>
- FootballManager: <https://aha-research.onrender.com/?app=FootballManager>
- Paradispartiet: <https://aha-research.onrender.com/?app=Paradispartiet>
- Enkeltstudie: <https://aha-research.onrender.com/?project=AHA-0002>

Det offentlige registeret kan leses som JSON på <https://aha-research.onrender.com/projects.json>. Ved maskinell integrering skal klienten kontrollere `schemaVersion`, bruke `id` som nøkkel og aldri tolke `publicationStatus: published` som fagfellevurdering eller avsluttet forskning. Artikkelarkivet kan også inneholde redaksjonelle forsknings-ID-er som ennå ikke har en prosjektoppføring.

Dette er lesetilgang og direkte lenker; appene har ennå ingen automatiske tilbakeskriv eller dataimport. Ingen persondata skal overføres gjennom dette offentlige registeret.

Paradisavisas forskningsseksjon kan åpne [publikasjonsoversikten](https://aha-research.onrender.com/?view=publications) og [Kunstens samfunnsanalyse](https://aha-research.onrender.com/?project=AHA-0010). Arkivkopien oppdatert 30. desember 2026 inneholder ni artikler.
