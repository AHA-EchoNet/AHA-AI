# AHA – samlet plan for innsiktsmotoren
**25. desember 2026 · utviklingsplan, ikke produksjonsgodkjenning**

Målet er ikke at AHA viser flere sitater eller produserer flere «innsikter». Målet er at den leser en kilde, skiller påstand fra observasjon, oppdager hva ny kunnskap endrer i tidligere forståelse, viser hvorfor, foreslår en bedre forklaring eller produktivt spørsmål, og bevarer det som faktisk er dokumentert.

Canonical SourceEvent / Signal / Insight, Chamber og Meta skal bestå. AHA-AI er språk-, lærings- og resonnementslaget. AHA-EchoNet er eksisterende bruker-, kilde-, innsikts- og forskningsinfrastruktur. Ingen konkurrerende personregister, kunnskapslager, innsiktskammer, reviewer eller ny parallell motor.

## 1. Faktisk inventar, ikke ønsket arkitektur

Status på de oppførte eksakte hodene ble sjekket 25.12. Merk at godkjent CI ikke er det samme som målbar forståelse eller produksjonsgodkjenning.

| Komponent | Faktisk mekanisme | Begrensning / prioritet |
|---|---|---|
| SourceEvent, Signal, consent og source-only | AHA-EchoNet `ahaSources.js`, `ahaIngest.js`, `ahaContracts.js`; eksisterende `skip_insight` og `semantic_insight_eligible` | Bevar eksakt identitet, versjon, tillatelse og grense mot assistant-svar. |
| Fagverket / begrepskalibrering | `ahaCalibrationIndex.js` bruker History Go fagregistre, `matchText` | Term- og delstrengtreff er gode kandidater, ikke semantisk identitet eller kausalitet. |
| Chamber / semantisk input | `insightsChamber.js`: råord, konsepter, claims, patterns, markers; canonical dokument [Semantic Core V1](https://github.com/EchoNetAHA/AHA-EchoNet/blob/007f27cccf76a4a9aff5c49681a944009798c6d0/docs/AHA_INSIGHT_ENGINE_SEMANTIC_CORE_V1.md) | Faktisk `extractClaims` returnerer tekstdeler, ikke dokumentets planlagte normaliserte proposisjoner. |
| Kandidatmatching og port | V2 quality gate, relation classifier, semantic synthesis contract | Eksakte sitater og ordlikhet alene er ikke semantisk belegg. |
| Syntese / eksplisitte premisser | [AHA-EchoNet #1183](https://github.com/EchoNetAHA/AHA-EchoNet/pull/1183), `94ea03104b170a1e019f38bc97f4af967bf29e14`, 5/5 CI, draft, ikke mergeable. Eksisterende `ahaScopedPremises.js`, `ahaReasoningCore.js`, paired source guards og endpoint | Mye verifisert, avgrenset tekst-/målelogikk og gjenkjenning; ikke generell semantisk analyse, ingen live modellkvalitet. Rebruk, ikke ny parallell premissmotor. |
| Quality gate strukturell feil | [AHA-EchoNet #1304](https://github.com/EchoNetAHA/AHA-EchoNet/pull/1304), `0c2ae34b2a2cf9163e51e41e41dfe40b0cc6e336`, 4/5 CI, draft, ikke mergeable | Krever faktisk støtteanker, ikke bare begrensninger; årsaksmarkør må være i støtteanker. Fokusert test bestått på rettelsen, feiler på gammel gate. Full CI feiler 490/492 fordi to produksjonsbevis gjelder forrige gate-hash. **Ikke endre/omgå bevisporten.** Nytt gyldig produksjonsbevis må innhentes i godkjent pilot. |
| Dialektisk review, retrieval og modeller | [AHA-EchoNet #1318](https://github.com/EchoNetAHA/AHA-EchoNet/pull/1318), `7a44dc55cac8f06866af5aeea7dbc8e339d27c1f`, 38/38 CI, draft, ikke mergeable. SourceBridge, Comparison, Review, local pilot, existing V2 and reviewer contract. [AHA-AI #2](https://github.com/AHA-EchoNet/AHA-AI/pull/2) companion | Eksplisitt source selection og live consent, ingen automatisk aktivering. Tidligere Qwen3-adaptasjon 15/24 i fersk utviklingstest, ikke godkjent. Feltvis generering og kunnskapssekvens er forsøksoppsett, ikke autonome innsikter. |
| AHA-AI språk / læring / kildekritisk evidens | [AHA-AI #3](https://github.com/AHA-EchoNet/AHA-AI/pull/3), Academy/Micro, eksisterende evidence reasoning, verified retrieval, dialogue and bridge | 144 originale syntetiske train candidates kontrollert, 120 separate evalueringsoppgaver gjenstår; ingen ny training. Direkte kildesvar/avgrenset kontekst fungerer i demo. Ikke bruk dem som dokumentasjon på fri forståelse. |
| Meta og downstream | `metaInsightsEngine.js` eksisterende concept index, graph, temporal, tensions, recommendations; Chamber lifecycle | Meta må ikke stadig reanalysere eller forveksle assistenttekst med varig innsikt. Rikere, verifisert input må komme først. |
| Forskningskjeden | [#1692](https://github.com/EchoNetAHA/AHA-EchoNet/pull/1692) V74 `278daf3` 7/7 CI; [#1693](https://github.com/EchoNetAHA/AHA-EchoNet/pull/1693) V75 `7546cff` 3/3; [#1694](https://github.com/EchoNetAHA/AHA-EchoNet/pull/1694) V76 `aa7403e` 3/3, alle separate stablede draft-PRer | Originale arkiver / DOI / påstandsversjon / syntese / separat revisjonsbeslutning. Ikke bland foreløpig forskning med canonical chamber, ikke kopier motoren. |

## 2. Målbare svakheter

- Faktisk V2 + strengere eksisterende retrieval, 12 gamle konstruerte fagpar: 4/6 relevante, 3/6 irrelevante tatt inn. Bredere første søk: 6/6 relevante, 5/6 irrelevante. En egen semantisk reviewer forventes, men er ikke selvstendig verifisert.
- Ny separat authored utviklingsprøve, 12 nye fagpar: streng 1/6 treff, bred 2/6, to av seks irrelevante går gjennom. Tre relevante nye kontekster under ordlikhetsterskelen; en relevant arkivpåstand stoppet av kausalitetsklassifikasjon. Fullstendig semantisk kvalitet er ikke målt av noen av disse filtrene.
- Eksakt canonical Chamber-konseptekstraksjon lagt inn i V2 shadow gir ingen forbedring på disse 24 og øker score for enkelte irrelevante sammenstillinger. Ikke aktiver dette.
- #1183s faktiske eksisterende eksplisitte premissparser er en viktig fungerende avgrensning: separat lokal prøve 13/13, med betinget kontra rapportert konklusjon, scope-avslag, uttrykkelig begrepsdefinisjon, nødvendige kontra tilstrekkelige vilkår, rettelse/tilbaketrekking, eksakte kildeanker. Dette er ikke fri tekstforståelse.
- #1304s strukturelle rettelse består egen test mens gammelt V2 avviker; full kjede har fortsatt produksjonsbevis for gammel kvalitetshash.
- 6.4s kontekstrevisjon hadde én browser-workflow rød (16/17 grønne): den gamle smoke-testen forventet uttrykket «Kildene er uenige» ved forskjellig tid og metode. Rett testens forventning til den nye, semantisk presise atferden, med positiv og negativ kontroll, uten å senke kvalitetskravet.

## 3. Produksjonsrekkefølge

| Arbeidsbolk | Konkret endring / gjenbruk | Ferdigkriterium |
|---|---|---|
| **P0: én samlet oversikt og harde grenser** | Avstem alle eksisterende PR-er opp mot ferskt main, identifiser overlapp og konflikter. Eksakt commit-identitet, unchanged proven evidence, godkjennings-/kildesperre. #1304s sikkerhetsrettelse skal konsolideres når ny faktisk proof foreligger, ikke ved å omskrive historiske kontrollsummer. Oppdater AHA-AI sin CI-regresjon. | Ingen tapte endringer, alle relevante CI grønne, evidens/consent avvises ved endret/revoked source; ingen merge/deploy før godkjenning. |
| **P1: semantisk mellomrepresentasjon** | Bruk eksisterende Semantic Core V1 Claim-kontrakt. Bevar SourceEvent. Implementer kildeankret subject, predicate, object, scope, polarity, modality og eksakte spans i den eksisterende evidence-reasoning-kjeden. Skille rå etiketter fra canonical ID; eksplisitt scope/definition før samsvar. Rebruk #1183s scopedPremises/ReasoningCore til nødvendige og tilstrekkelige premisser, ikke omskriv inferens. | Skill ulike referenter/egenskaper/tider/metoder og ulike epistemiske nivåer; ingen falsk direkte konflikt når identitet/scope ikke er dokumentert. Ukjent eller flertydig kilde avstår. Kontroller friere ordstilling separat. |
| **P2: kandidatgjenfinning og semantisk vurdering** | Behold eksisterende dialectical SourceBridge/Comparison/Review og V2 som første kandidatlag. Utvid review-callbackens faktiske sammenligningsinput fra verifisert Claim/evidens. Skille relevant ny betingelse, reell motsetning, ulik variabel/referent, duplikat og uavklart. Ikke la høy ordlikhet være godkjenning. Scope og kildebegrensning må følge kandidaten. | Ny, separat fryst test viser bedre recall uten økt falsk treff; per-case failure review; ikke hardkod tidligere diagnosefasit. Ved manglende semantisk vurdering avstår motoren, ikke påstår innsikt. |
| **P3: syntese, selvkritikk og motbelegg** | Bruk eksisterende Synthesis Contract V2, #1183s kildescope/paired checks og #1318s eksisterende review rubric. Én kilde/relasjon om gangen, flere hypoteser, det som bevares/endres, alternativ forklaring, usikkerhet og produktivt spørsmål. Skill modelltekst fra kildebelegg og strukturport. | Sitatanker fra begge nødvendige kilder, korrekt negasjon/kvantifisering/måleenhet/metode, ingen skjult kausal antakelse, meningsfull ny forståelse fremfor omskriving. Kvalitet på faktisk kandidat vurderes særskilt fra hvorvidt porten fungerer. |
| **P4: Micro og semantisk læring** | Fullfør separat 48 validerings- og 72 holdout-oppgaver; frys data og train-only tokenizer. Eksisterende kontrastpar/ranker, dokumenterte frø, kontroll uten tekst og uten rekkefølgeeffekt. Legg til egen semantisk innsiktsreview-korpus med tydelige relevante/irrelevante varianter, ikke resirkuler tidligere evalueringsfasit. Sammenlign med eksisterende forskningsreferanse bare innen godkjent modell-/datagrense. | Uavhengig blind holdout og robust semantisk diskriminering; rapporter falske positive, miss, avståelse og begge riktige i hvert par. Første trening først etter separat freeze/quality review og avtalt scope. Ingen påstand om trening som ikke har kjørt. |
| **P5: varig innsikt og Meta** | Canonical Chamber og Meta forblir én sann kilde. Støtte fra godkjent originalbelegg og eksplisitt revisjonsbeslutning. Insiktsstatus suggested/accepted/edited/rejected/archived/merged. Ingen auto-merge, ingen chat-svar inn som brukerens påstand. Meta skal lese godkjente objekter og evolusjon, ikke sealteste modellen på nytt. | Revoked/endret kilde gir staleness og ny vurdering; duplikat gir ikke sterkere bevis; tidligere versjon bevares. Proveniens følger alle projections. |
| **P6: forskningssyklus og publisering** | Rebruk V74–V76 forskningsrevisjon og originalarkiv/DOI-innhenting, separate reviewers, eksakt claim-versjon, uenighet uten majoritetsavstemning. Valg av videre forskning avhenger av manglende evidens. Koble resultatet som godkjent source event, ikke skrive kanonisk direkte fra preview. | Forskningsresultat tydelig scope og usikkerhet; ekte source approval; revision preview og håndtering av senere kildeendring. Ingen uautoriserte nettverkskall, behandling, release eller publisering. |

## 4. Felles kvalitetsport

Bruk det eksisterende [independent evaluation protocol fra #1318](https://github.com/EchoNetAHA/AHA-EchoNet/blob/7a44dc55cac8f06866af5aeea7dbc8e339d27c1f/experiments/dialectical-qwen3-reference/INDEPENDENT_EVALUATION_PROTOCOL.md): minst 48 nye tilfeller i minst fire godkjente fagområder, to uavhengige blinde vurderinger og tredje ved uenighet. Frys baseline, data-ID, kildeversjoner, modell/parametre og rubric før prøve. Vurder kildefidelitet, ny forståelse, bevaring, alternativ forklaring, produktivt spørsmål og kalibrert usikkerhet. Ingen vesentlig grunnløs påstand; alle ankre kontrollerbare; prosentmål krever særskilt godkjent protokoll og uavhengig vurdering. Gjør uavklarte, motstridende og irrelevante kilder til eksplisitte negative kontroller. Ikke la enkel CI, demo, authored rubric eller modellens egen bedømmelse være produksjonsbevis.

## 5. Denne puljen

- Korrigert eksisterende full nettleser-smoke slik at den tester semantisk riktig kontekstmelding, ikke den gamle feilslutningen. Samme fullstendige nettleserflyt lokalt i tre bredder med tydelig merket prediktor-testdobbel; vanlig CI kjører fremdeles ekte syntetisk modell.
- Utvidet eksisterende Academy evidence parser med read-only normalisert Claim-projeksjon, eksakt scope, subjekt, predikat, objekt, polaritet, modalitet og kildeanker. Sammenligner bare én entydig kontrollert påstand per kilde; ulike scope, objekter, egenskaper, epistemiske nivåer, duplikater og uavklart input kan ikke bli direkte motbelegg; ingen ny canonical ID eller sannhetsdom.
- Kontrollert faktisk upstream-reasoning og eksisterende gate-rettelse i egne isolerte lokale prøver. Ingen produksjonsmoduler på upstream er endret i denne puljen, og ingen PR er merget. Neste produktbolk er P1/P2 (kildeankret proposisjonsgrunnlag og semantisk reviewer); samtidig fullføre P4-evaluering før training.

## 6. Oppfølgingsstatus 25.12 kl. 08.03 (utviklingskandidat)

- 6.5: alle 17/17 GitHub-kontroller besto på commit `24de4a69`.
- P4: 264 syntetiske oppgaver frosset (144 train, 48 val, 72 holdout). Fire lokale forsøk med eksisterende ContextEncoder (254 593 parametere, to seeds × fulltekst/kontroll uten tekst × 150 oppdateringer). Begge fulltekstforsøk valgte steg 0 på validering. Ingen dokumentert læringsgevinst; ikke aktiver modellen. Holdout er brukt én gang og skal ikke brukes til tuning eller ny uavhengig vurdering.
- P1: den eksisterende kontrollerte påstandssammenligningen kan nå ta et eksplisitt kontrollert mål (scope, subjekt, egenskap). Den matcher én entydig proposisjon i hver fullstendig lesbare kilde, og lar øvrige påstander bli stående i den reproduserbare evidenskvitteringen. Manglende mål, flere målutsagn, uforståtte setninger og forskjellige epistemiske nivåer blir ikke gjort til motbelegg. Ingen generell fri-tekstparser, identitetsverifikasjon eller autonom godkjenning.
- 22/22 fokuserte enhetstester, inklusive fire nye regresjonskontroller som feiler på forrige versjon. En separat utviklingsmatrise med 36 forfatterkonstruerte kontrollerte tilfeller i seks situasjoner ga forventet avgrensningsstatus i 36/36. Den gamle metoden avsto på 30 flerpåstandskilder; den nye metoden matcher 12 entydige mål og avstår eksplisitt fra de øvrige. Dette er en funksjonstest, ikke målt generell semantisk kvalitet.
- P2: den eksisterende SourceBridge/Comparison/Review i EchoNet-grenen 7a44dc55 er undersøkt. Den mistet allerede tilgjengelig type/opphav og bekreftelsesversjon ved sammenligning. En feltbevarende rettelse er testet separat: 84/84 lokale kontroller, fire nye feiler på gammel kode. Fortsatt kun eksplisitt kildeutvelgelse og utkast for menneskelig vurdering, ingen automatisk realitets- eller årsaksdom. Grenstatus og produksjonsbevis må kontrolleres separat.

## 7. Oppfølgingsstatus 25.12 kl. 08.48 (utviklingskandidater)

- P2/P5: EchoNet #1318 head `8cb0a223` er fast-forward-integrert etter at tidligere `65f35067` besto 39/39. Ny 16-filers kandidat består 123 lokale kontroller, inklusive uendret historisk proof. Ny CI pågår; ingen produksjonsaktivering. En ny 64-pars syntetisk stresstest gjennom faktisk gammel og ny produktprojeksjon viser 26 feilaktige sammenslåinger før, 0 etter; de leksikalske relasjonsetikettene er fremdeles de samme. Eksakt replay er nå avgrenset fra semantisk vurdering. Ingen generalisert semantisk påstand.
- P1/P3: eksisterende `dialectical-assessment.cjs` kan nå ta eksplisitt annotert objekt og epistemisk modalitet i samme conditional proposition contract. Den lar ikke manglende objekt, ulike objekt, rapport kontra hypotese eller uavklart epistemisk status bli direkte motbelegg. Eldre kontrakt uten de nye feltene er bevart som betinget sammenligning, aldri verifisert sannhet. 17 fokuserte/regresjonstester + tre memory-kontroller og én teacher-kompatibilitetstest består; de nye feltene er **oppgitte annotasjoner**, ikke automatisk ekstraherte eller verifiserte semantiske IDs.
- P4: tidligere syntetiske korpus hadde 72 treningspar og 72 unike familier; valideringen hadde 24 andre familier, 30,7 % forekomster av ord som ikke fantes i treningen. Ny original læreplan: åtte gjentatte familier, 96 trening / 32 validering / 32 separat frosset test. Matchede train/val-forsøk (2 frø, old-only kontra old+new, 100 steg; samme train-only tokenizer, ingen holdout lest) ga henholdsvis 18/32 og 18/32 på ny validering for seed 42, 17/32 og 18/32 for seed 43. Begge-riktige par 3/16 kontra 3/16 og 2/16 kontra 3/16. Ingen meningsfull robust læringsgevinst dokumentert, ingen modell valgt for produksjon. 
- Neste læringslag: 16 naturlige rolleoppgaver har 64 bokstavelige slot-annotasjoner med kildeposisjoner; 16 eksplisitte premissoppgaver har håndannotert normalisering og 16/16 korrekt logisk resultat fra eksisterende `ahaScopedPremises`. 64 nye kontrollerte læreroppgaver (48/16 train/val) er laget med faktisk eksisterende premissmotor og eksakte traces; nytt holdout kreves før forsøket kan omtales som uavhengig. De strukturelle datasettkandidatene holdes separat fra godkjent trening, og påstandsregisteret endres ikke.
- Frozen Academy 14.5: per-kilde-setning og eksakt kjent forbindelsesuttrykk ga 12/12 på utviklingstilfellene, men 14/16 på nye forfatterkonstruerte prøver; to feiltolkninger av kildeattribusjon/benektelse gjenstår. Ikke aktiver denne modellen eller påstå årsaksforståelse. Bruk eksisterende typed/modalitet-kontrakt og kildeankre for eksplisitt vurdering; ikke konstruer en ny heuristisk sannhetsmotor.

### 7.2 – treningsetiketter må peke på riktig forekomst (25.12)

Den eksisterende Academy 14.4 årsak/virkning-modellen brukte første forekomst av
målets ord som treningsindeks. Det er feil når samme ord dukker opp i en annen
setning. Den samme modellen kan nå lære fra eksakte originale UTF-16-posisjoner
for enkeltord; legacy ordmål og frosne vekter er bevart. Ugyldig, delvis eller
feilplassert anker, ukjent ord og ufullstendig rollepar avvises. Kandidatuttak med
posisjon er eksplisitt uverifisert; det er ikke kausalitetsbevis eller en generell
grammatisk aktørmodell. Flerordsroller og modalitet må fortsatt håndteres i
eksisterende semantiske mellomrepresentasjon.

En lokal, original syntetisk diagnose frøs 64 treningseksempler og 32
valideringseksempler i nye emner, men med samme åtte mønstre. Den påviste feil
førsteforekomstetikett i 48/64 treningsrader. Samme eksisterende modell og
20-epokers lærer: ved legacy etiketter fikk den 32/32 riktige ordpar/avståelser
men bare 8/32 riktige kildelokaliseringer; eksakte etiketter ga 32/32 i begge.
Dette er **mønsterbundet**, ikke generell forståelse. En separat ny utfordring
med 24 friere tilfeller (12 positive og 12 negative), frosset før prøve og ikke
brukt i trening, ga 16/24 for begge nye modeller, bare fire av tolv positive.
Den frosne gamle modellen fikk 13/24 (én av tolv positive). Ingen falske
positive i akkurat disse tolv negative kontrollene; mye manglende gjenkjenning.
Ingen produksjonsvekter er endret eller godkjent, ingen uavhengig menneskelig
evaluering og ingen effekt på Micro-svarmodellen er dokumentert.

Neste arbeid: kildepresis flerords- og rolleannotasjon med eksplisitt
modalitet/negasjon/attribution og eksisterende premisslærer, uten å bruke de
fryste utfordringstilfellene som treningsdata. Vurder ord og kildested separat.

### Fase 7.4 – direkte fagbeskrivelser og sammenhengende kildeoppfølging

En eksakt, entydig emnetittel fra én godkjent norsk fag- eller skrivekilde kan
nå besvares med kildens egen komplette, avgrensede beskrivelse ved «hva er»,
«forklar» og «hva vet vi om». Det er en kildeekstraksjon, ikke en automatisk
kollektiv syntese eller et sannhetsbevis. Mulige konkurrerende kilder,
ufullstendige setninger, forbehold eller eksplisitt hypotesetilskrivning gir
avståelse/review. Samme eksisterende answer-audit gjenspiller kildevalg,
sitat og svar. Statisk demovisning avleder sine endelige, begrensede ruter fra
samme Python-regel ved bygging; ingen ny nettlesermotor.

Samtalelaget kan gjenbruke en tidligere kildebelagt instrumentopplysning til
«Hva brukes det til?» innen den eksisterende formålsgrammatikken. Klientens
samtaletilstand inneholder bare det tidligere verifiserbare spørsmålet,
kilde-ID og fingeravtrykk av belegget; dette er en hint, ikke autorisasjon.
Begge uttrekk gjenspilles mot gjeldende oppslagsindeks og eksakt kilde,
inkludert revisjon. Endret belegg/tema avviser uten modellgjetning.
«Hvorfor?» og «Hvordan skjer det?» kan få ut den eksisterende uttrykkelige
bidrar-til/gjennom-mekanismen når emnet er den eksakte effekten i samme
kilde. Manglende uttrykkelig mekanisme merkes, ikke oppfinnes.

Ingen produksjonskunnskap er endret, ingen ekstern modell er brukt.

### Kildeidentitet i faktiske kunnskapsforbindelser

Den eksisterende samtalen kan nå ta med eksakt tidligere verifisert record-ID
til den samme semantiske demografen. Ved samme dokumenttittel på flere poster
skal et tittelhint alene fortsatt avstå; et tidligere eksakt uttrekk
gjenspilles og må ha samme record-ID, sitat og proveniensfingeravtrykk før
grafnoden velges. Reviderte kilder, forfalsket klienttilstand og endret tema
gir ikke tilgang til en annen node. Kildespørsmål og læringsrekkefølge
beholder samme grunnlag, men bare faktisk gjennomgåtte relasjoner vises som
registrerte forbindelser; metadata forblir en separat, uverifisert kategori.
Ingen automatisk innsiktsregistrering eller godkjenning.

Den faktiske integrerte Chromium-flyten på 390/820/1180 px og den separate
syntetiske graf-fixturen med dublettittel på de samme breddene besto lokalt:
direkte svar, eksakt formål, kildeoppfølging, riktige reviewed edges,
læringsrekkefølge, ingen horisontal overflow og ingen eksterne nettforespørsler.
Browser-regresjonen er justert til å forvente det nye korrekte
«Svar fra kildeutdrag»-resultatet og fortsatt teste ekte eksperimentell
generering på et ikke-strukturert oppslag, ikke et allerede kildebelagt svar.
WebKit må verifiseres i CI.

Kildespørsmål etter et konkret faguttak gjenspiller også den eksakte tidligere
kilden, ikke et nytt tittelbasert kandidatsøk. «Kildegrunnlag fra tidligere svar»
vises separat fra arkets mulige kilder eller et nytt svar. Samme tittel er ikke
nok til å erstatte tidligere belegg. Ved ny forklaring eller mekanisme må
beskrivelsen ha samme beleggsfingeravtrykk; hvis ikke, vises tidligere kilde med
klar begrensning. Faglig sannhet/verifisering er fortsatt ikke etablert.


### Ordbokspørsmål og kildeoppfølging, 25.12

En skrivebeskyttet kandidatdiagnostikk mot det faktiske norske
språkregisteret (EchoNetAHA/AHA-EchoNet, revisjon
c9b15a346cdb830a6a276b8406ca22cd2431a951, blob
aa23f1ee55e3a359f29b9d973eda3827e22360e9) fant 2 439
kildekontrollerte oppslag med verifisert HTTPS-kilde og 29 andre.
Den gamle utvalgsregelen hentet 2 422/2 439 eksakte kandidater for
«Hva betyr …?»; 17 lange/punkterte oppslagsord falt utenfor.
Vanlig «Hva er …?» fant ingen ordbokkandidater i den isolerte
språkprøven. Etter forbedringen: 2 439/2 439 eksakte oppslag
for hver av tre spørsmålsformer (uten anførsel, med anførsel,
«Hva er …?»). Dette måler bare utvalg og eksakt uttrekk fra
kandidatteksten; det etablerer ikke betydningens faglige sannhet,
rettighetsklarering, produksjonsindeks eller trening.

En avgrenset fullstendig uttrykksregel tillater skilletegn og lange
oppslagsord, men krever samme ordlyd og samme kildeformat.
«Hva er …?» prioriterer eksakt fagtekst dersom den finnes;
en uavklart/konkurrerende fagkilde skjules ikke av ordbokoppslag.
«Hva er ordet …?» er et eksplisitt ordbokspørsmål. Svar-auditen
gjenspiller hele kildeutvalget. Den statiske demoen avleder samme
definisjonsrute fra Python, og beholdt språkbelegg kan vises igjen
med «Vis kilden» etter eksakt ID/fingeravtrykk-verifisering;
forfalsket tilstand avvises. Ingen hypotese eller ny forklaring
blir utledet fra selve orddefinisjonen.

Lokal integrert Chromium-test på 390/820/1180 px bekrefter
ordbetydning, kildereplay, avståelse fra oppdiktet årsak, ny
oversettelse og korrekt ny kilde. Kun syntetisk nettleserfixture,
ingen eksport av språkregisterets tekst eller automatisk
rettighetsgodkjenning.

### Fase 7.7 – uttrykk og ordtak med tydelig betydningsgrunnlag

Det faktiske klisjébiblioteket på EchoNet-revisjon `c9b15a346cdb830a6a276b8406ca22cd2431a951` (blob `2cafbba12eaccde53aed9b1dcfef8e4308fcee1b`) har 1 120 utkast. Den eksisterende `source_review.prepare` finner 532 kandidater med oppgitt verifisert betydningsbelegg; 588 ekskluderes, derav 51 uten kilder. Ingen av de 1 120 har redaksjonell godkjenning, og eksisterende `approved_export` avviser den uavklarte køen. Bruksbelegg alene er ikke definisjonsbelegg. 16 utvalgte oppføringer er kontrollert mot de registrerte ordbokslenkene: tre støttet, tolv med presiseringsforslag, én holdt for avklaring av variant. Dette er avgrensede faglige forslag, ingen trenings- eller redistribusjonsgodkjenning.

Den eksisterende språkspørringen oppfatter nå eksplisitt «Hva betyr uttrykket …?», «Hva betyr ordtaket …?», «Hva er uttrykket …?» og «Hva er ordtaket …?» som ordrett betydningsoppslag. Den statiske demobyggingen prioriterer samme eksplisitte rute og binder ikke prefiksord i en lagret tittel til feil oppslag. Negasjon, utelatt ord og andre ikke-eksakte varianter omtolkes ikke; det er viktig fordi registeret kan ha en benektende variant av et positivt uttrykk. Kandidatdiagnostikken mot de 532 uavklarte oppføringene ga 532/532 for den gamle enkle spørsmålsformen, 0/532 for hver av fire eksplisitte former før rettelsen, og 532/532 per form etter rettelsen (2 660/2 660 totalt). Kun teknisk uttrekk av kandidattekst i minnet, ikke faglig godkjenning eller produksjonseksport. Konflikt, revidert kilde og ufullstendig uttrykk må fortsatt håndteres av eksisterende evidensaudit. Ingen nye alias-, kilde- eller treningsregistre.

35 lokale Python-tester for svarmotor og statisk demo, inklusive JS-paritet, samt 12 tester for eksisterende uttrykksadapter og kildegjennomgang, bestått. Egen syntetisk test viser at positiv betydning ikke overføres til benektet eller forkortet uttrykk.

### Fase 7.8 – begrepsdefinisjoner med bevart faglig avgrensning

Ved gjennomgang av fire faktiske Fagverk-kapitler (History Go-revisjon
`edb49a3d5985aae8c6895aa87128d1ffe56626a0`: forvaltning, parlamentarisme,
vitenskapelig metode og fysikk), leser den eksisterende adapteren 18 moduler
med 296 kandidater: 234 fagavsnitt og 62 begrepsdefinisjoner. Alle 361
henvisningsforekomster i avsnittene kan knyttes til 195 ulike oppføringer
i de fire tilhørende påstandsregistrene med registrert verifisert status
og eksisterende kilde-ID; dette er en strukturell kontroll, ikke en ny
faglig bekreftelse. Begrepene har ikke direkte påstands-ID fra adapteren.
Ni faktiske begreper er kontrollert særskilt mot offentlige primærkilder
(Stortinget, NIST, National Academies, UNESCO, CERN og NASA); sju støttes
og to bør presiseres. Ingen av de 296 kandidater godkjennes automatisk.

Fagverksadapteren hadde allerede et eksplisitt skille mellom begrep og
fagavsnitt, men normaliseringen kastet feltet `trace_type`. Dermed kunne
den konservative svarmotoren ikke gjenkjenne godkjente ordlisteoppføringer
med oppramsinger, negasjon eller tydelig kapittelavgrensning. Den bevarer
nå den kontrollerte spor-typen for subjektposter, med eksakt lokal
begreps-ID eller avsnitts-ID og påstandsreferanser. Eksisterende
kildegjennomgang viser typen, kildeinterne påstands-ID-er og teksthash
uten selve teksten; en levert sporbeskrivelse må stemme med det
pinnede dokumentet når eksplisitt godkjente rader eksporteres.

Det avgrensede språkoppslaget siterer nå én fullstendig, eksplisitt
begrepsdefinisjon når samtlige kildebelegg har samme gyldige type og
begrepslokator. Det bevarer alle negasjoner, oppramsinger og forbehold,
uten å utlede en ny årsak eller generell påstand. Hypoteser, spørsmål,
blandede/usikre kilder og konkurrerende svar avvises fortsatt. Vanlige
fagavsnitt får ikke disse privilegiene. «Forklar» og «Hva vet vi om»
aksepterer dessuten eksakte sammensatte titler som «Mål- og
resultatstyring». Skrivebeskyttet kandidatdiagnostikk: 75/186 eksakte
uttrekk før, 186/186 etter, over tre spørsmålsformer og 62 begreper;
37 begreper har komma, forbehold eller avgrensende språk. Dette er
teknisk kildeuttrekk, ikke generell språkforståelse eller faglig
godkjenning. Ingen korpus- eller modelltrening, ingen produksjonseksport.

### Fase 7.9 – to begreper, to kontrollerte kildegrunnlag

Eksplisitte «Hva er forskjellen mellom/på X og Y?» og «Sammenlign X og Y»
bruker de eksisterende eksakte fagbeskrivelsene. Sitater rundt et begrep med
intern «og» avgrenser det. Hver side må ha én entydig norsk fagkilde, separat
identitet og ordrett beskrivelse; uavklart kilde, emneavgrensing, manglende
side eller tvetydighet gir avståelse. Dette er **to kildebelagte beskrivelser**,
ikke en bekreftet differanse, motsetning eller årsaksslutning. Det opprinnelige
énkildekravet for direkte svar er uendret. En separat utgang i samme svaraudit
gjenspiller begge eksakte kildesøk, sitat, kilde-ID, rekkefølge og revisjon,
uten modelltekst. Samtalens «Vis kildene» gjenspiller begge med de samme
fingeravtrykkene og avgrensningene; endringer gir avståelse. Oppfølgende
«Hvorfor?» eller «Hva skiller dem?» oppfinner ingen ny påstand.

Den statiske syntetiske demoen komponerer kun eksisterende genererte
enkeltoppslag, med samme prefikser og avståelsesregler. 126 lokale
unittest-kontroller (124 bestått, 2 eksisterende hoppet over), herunder
HTTP-flyt, manipulasjonsforsøk, eksakt konjunksjonsavgrensing og Node-paritet.
Nettleserregresjon er føyd til de eksisterende integrerte, statiske og offline
Chromium/WebKit-kjøringene; lokal nettleserbinær var ikke tilgjengelig.

Separat kandidatdiagnose på det eksisterende, uavklarte utdraget av fire
History Go Fagverk-kapitler ved edb49a3d5985aae8c6895aa87128d1ffe56626a0:
62 definisjoner, alle 3 782 ordnede par av ulike titler bevarte begge nøyaktige
kildeidentiteter og hele definisjoner. Ingen kandidater godkjent, eksportert,
faktaverifisert i denne puljen eller brukt til trening. Neste steg: eksisterende
faglig godkjente kontrastrelasjoner, med egne begrunnelser og belegg for
faktiske forskjeller, der slike finnes; ingen automatisk semantisk forbindelse
bare fordi to definisjoner kan hentes.

### Fase 8.0 – gjennomgått begrepsforskjell, med separat beleggsbinding

Nettleserporten fra 7.9 avdekket at den nye testen feilaktig forutsatte at
Tidevann inngikk i den låste søkeindeksen. Begrepet er i den separate
evalueringsgruppen; at motoren ikke svarte var korrekt. Det integrerte
smokescenariet verifiserer nå eksplisitt denne avståelsen, statiske og offline
scenarier bruker de reelt søkbare begrepene Fotosyntese og Vann og karbondioksid.
Det låste opprinnelige korpuset, splitt og modellgrunnlaget er uendret.
En separat kortlivet syntetisk testserver i eksisterende integrert
Chromium/WebKit-jobb kontrollerer den positive to-kilders flyten.

Eksisterende `semantic_links.validate_links` og kildeindeks brukes til å
hente nøyaktig én eksplisitt gjennomgått `contrasts_with`-forbindelse mellom
de to kilde-ID-ene, etter ny kontroll av indeks, hele sitater og revisjoner.
De to tekstspennene og redaksjonell begrunnelse vises separat fra den
ordrette kildeekstraksjonen, markert som gjennomgått demoforbindelse, ikke
faktaverifisert modelltekst. En vanlig `related_to`-forbindelse eller delt
metadata er ikke nok. Oppfølging gjenspiller også fingeravtrykket av
kontrasten; tilbaketrukket eller endret belegg gir avståelse. Kun eksplisitt
lokal syntetisk gjennomgangsbunt er aktivert, ikke en produksjonsgraf.

129 lokale tester, 127 bestått og 2 eksisterende hoppet over. Det omfatter
HTTP, Node/static-paritet og avvisning av uautoriserte, dupliserte, utdaterte
og feilbundne relasjoner. Egen loopback-test av den nye testserveren og den
faktisk bygde statiske indeksens nye positive par består. Utvidede
nettlesertester avventer GitHub; lokal nettleserbinær mangler.

Privat redaksjonell gjennomgang av fem faktiske begrepspar i de fire tidligere
låste Fagverk-kapitlene: NASEM-spesifikke reproducibility/replicability er en
reell begrepskontrast med samme kontra nye data; kalibrering/måleusikkerhet
krever definisjonspresisering med VIM 2.39/2.26. Kalibrering/sporbarhet og
sporbarhet/usikkerhet er beslektede, ikke motsetninger. Negativ parlamentarisme
er en variant av parlamentarisme, ikke dens motsetning. Behold alle fem som
utkast; ingen kanoniske eller treningsdata er godkjent.

### Fase 8.1 – bind faglig relasjonsutkast til eksisterende kildegjennomgang

Gjennomgangen av faktisk PR-tre og dokumentasjon viser at
`source_review` og `freeze_corpus` allerede er opptaksporten for
Fagverket, mens `semantic_links` har separat eksplisitt relasjonsgodkjenning.
Det undersøkte repoet inneholder ikke et godkjent reelt korpus eller et
godkjent reelt relasjonsregister. Ikke forveksle kildesjekket ordlyd,
kilde- og rettighetsgodkjenning eller faglig vurdering av en relasjon.

Eksisterende `semantic_links.py --prepare-fagverk` kan nå binde et privat
kontrastutkast til den faktiske, låste, gjennomgåtte søkeindeksen.
Nøyaktig kilde/revisjon, postnøkkel, type, heltekst-hash og tittel må
samsvare; tvetydighet, endring, fravær og holdout avvises. Bevarer
opprinnelig kilde også ved sammenslått identisk tekst. Uavklarte eller
beslektede, ikke kontrastive par blir liggende. Den nye utgangen er en
privat kladd med `approved:false`, aldri en aktiv relasjonsbunt. Etter
separat reell semantisk og rettighetsvurdering brukes den opprinnelige
link-validatoren. Kildereferanser for begrunnelsen holdes adskilt fra
endepunktenes kildebelegg, valideres som HTTPS og videreføres i den
syntetiske samtalen. Endret begrunnelseskilde gjør tidligere
samtalekontekst utdatert. Ingen nye modell-, trenings- eller publiseringsløp.

Ti private faglige parforslag, fem fra forrige etappe og fem nye fra DFØ,
Stortinget, MIT og norsk lovforarbeid: fire kontrastkandidater, seks hold.
20/20 endepunktreferanser verifisert mot de faktiske eksisterende uavklarte
kildekøene i sju moduler fra History Go-revisjon
edb49a3d5985aae8c6895aa87128d1ffe56626a0. Ingen ekte korpus eksportert.
Et rent tomindeksdiagnostikum gir fire uavklarte og seks avventende par,
ingen godkjente lenker. Dette er ikke et produksjonskorpus.

### Fase 8.2 – Fagverkets registrerte fagkilder i svargrunnlaget

Eksisterende source_review og History Go-adapter støtter nå en valgfri, låst
`claims.json` fra samme fagkapittel. Samme modul, kilde-revisjon, kapittel,
skjema og SHA-256 må samsvare ved klargjøring og godkjent import. Eksakt
påstands-ID, registrert verified-status, used_in-seksjon og entydige
kilde-ID-er er kontrollert. Den opprinnelige godkjenningsporten for
kilde, personvern, rettigheter, kanoniske fakta og korpussplitt er uendret.
Gamle køer uten påstandsregister virker fortsatt, men kan ikke smyge inn
registrerte fagkilder uten registerbytes. Det eksporteres ikke eksterne
påstandstekster. Begreper uten registrerte påstands-ID-er får ikke
oppdiktet kildekjede.

```sh
python knowledge/source_review.py prepare MODUL.json --adapter fagverk --repo Paradispartiet/History-Go --revision FULL_SHA --path data/fagverk/FAG/KAPITTEL/01-grunnlag.json --claim-registry CLAIMS.json --out PRIVATE/queue.json
python knowledge/source_review.py import --fagverk-pair MODUL.json PRIVATE/queue.json CLAIMS.json --pair OTHER.json OTHER-REVIEW.json --out PRIVATE/corpus
```

Normaliseringen bevarer registrerte kilder under den eksisterende
opprinnelsen per Fagverk-sitat, inkludert registersti, revisjon, hash,
påstands-ID, kilde-ID, etikett, utgiver, type, URL og kildested.
Revisjon, kapittel, eksakt påstandsdekning, URL og konflikt mellom
kildeidentiteter valideres. Eksisterende kildeaudit og samtalegjenspilling
binder den komplette kildereferansen. Nettgrensesnittet viser kildene under
en egen utfoldbar del for hele avsnittet; ingen påstand om uavhengig
faktasannhet, ingen automatisk ekstern henting. Statiske syntetiske demoer
fortsetter å utelate privat kilde- og gjennomgangsmetadata.

22/22 faktisk låste kildeblobs kontrollert: 18 moduler, fire
påstandsregistre fra History-Go edb49a3d5985aae8c6895aa87128d1ffe56626a0.
234/234 avsnitt med 361 påstandsreferanser ble løst til 195 registrerte
påstander og 126 kapittellokale kilder; 62/62 begreper forble uten
konstruerte påstandsreferanser. 296 køoppføringer fortsatt uavklart; ingen
godkjent eksport eller trening. Åtte reelle påstander stikkprøvekontrollert
mot kildene hos Regjeringen, Stortinget, OECD, EU og MIT: sju støttet
innenfor angitt avgrensning, én delvis støttet med behov for mer presis
laboratoriekilde. Registrert used_in er en seksjonskobling, ikke bevis for
at hver setning i hele avsnittet følger av hver enkelt påstand.
152 lokale kontroller (150 bestått, 2 eksisterende hoppet over), inkludert
syntetisk HTTP-svar med registrerte kilder og oppfølging, avvisning av
endret register, manglende/dupliserte påstander, metadataforfalskning og
uavklarte godkjenninger. Chromium/WebKit-smoke er utvidet, CI gjenstår.

### Felles arbeidsplan 25.12 kl. 13.13 – pilot foran nye demonstrasjoner

Brukerens prioritet er både en fungerende Micro og en samlet kanonisk
kunnskapsmotor som gjenbruker Knowledge, Fagverket og eksisterende atlas.
Det er én felles produktmilepæl, ikke tre konkurrerende motorer. Fortsett
P0–P6 ovenfor og mål kvalitet i en faktisk sammenhengende privat samtale.

**Verifisert status:** #3 på `a65d72cedc70d04dd77a0bd733f3e4b32baaafe1`
har 18/18 PR-kjøringer og 5/5 push-kjøringer, alle grønne (23 totalt;
inkludert de integrerte og statiske nettleserportene). #1318 på
`2a4b464ec0ffd87b23ea58fabe8f94cd40c4f907` har 40/40 grønne PR-kjøringer.
Begge er åpne drafts. Grønne kontroller beviser ikke fri tekstproduksjon.
Micro-syntesetesten har fortsatt tomme utkast.

**P0 – virkelig gjenstående portfeil:** #1304 og #1318 har sammenlignet
samme felles base `2a7c3ef7c11223a9c74da37f3564858331f1c136`; #1318 er
79 commits foran og 2 bak #1304. De to unike #1304-committene berører
bare `js/ahaInsightQualityGateV2.js` og dens fokuserte test. Faktiske
Git-blobber fra begge hoder er lokalt verifisert. #1318s gjeldende gate
feiler to av de tre nye isolerte #1304-regresjonene: den aksepterer
begrensningsbelegg uten støttende anker, og behandler årsaksmarkør i et
begrensningsbelegg som positivt årsaksbelegg. Rettelsen består 3/3, og
den eldre fokuserte testen består på den gamle gate. #1304s fulle Node-jobb
feilet på to historiske produksjonsbevis bundet til gammel gate-hash.
Behold rettelsen som separat kandidat, prøv den i den eksisterende
helhetlige private pilotkjeden og skaff gyldig nytt proof etter autorisert
pilot. Ikke slå sammen eller svekk den historiske bevisporten.

**P4 – faktisk ny trening:** 132 nye, originale syntetiske scenefamilier
med 264 spørsmål, 144 train / 48 validation / 72 final holdout; seks
resonnementsdimensjoner. Holdout er frosset før kjøring, scenegrupper er
adskilt. Eksisterende Micro-baserte Academy Ranker (511 617 parametere)
og trener på PyTorch 2.6.0 CPU, to frø, matchede old-only/combined armer,
150 optimizer-steg per arm (600 totalt). Seed 42 beholdt initialvektene
(33/72 i begge armer, 5/36 komplette kildepar). Seed 43: 34/72 til 44/72,
4/36 til 10/36 komplette kildepar; valgt steg 25. Uten kilden 36/72,
0/36 komplette par; gammel Academy-prøve 15/28 til 12/28 hos seed 43.
Ikke robust; ingen vekter oppgradert. Dette måler kandidatrangering,
ikke fri generering. Data, kjøringsrapport og diagnostiske vekter er
beholdt privat, separat fra produksjon. Holdout skal aldri brukes til
justering eller ny uavhengig prøve. Prioriter neste trinn parvis
kildeavhengig læring i eksisterende modell, med train/validation og
ny uavhengig paraphrase-test frosset før eventuell sluttevaluering.

**P1/P2 – samlet kanonisk dekning:** faktisk History Go main
`aec5bae7ea4b8bede0ce881893cea1d3895487d7` har den eksisterende Knowledge
unit-kontrakten, stabile ID-er og Fagverk-release: 19 hovedfag og én
spesialisering, 191 kapitler, 497 moduler, 1 473 filreferanser, ingen
manglende obligatoriske filer ifølge release. Dette er strukturell
inventardekning, ikke all verdens kunnskap. Aktiv EchoNet Fagverk Bridge V2
peker på `0e693a0c489580288446c00deb6a076b12c14eb5` med 190 kapitler og
1 310 filreferanser. Eksisterende sync-gren
`automation/history-go-fagverk-release` ved `e55b6a1de5cc30ef34fbf8c117a528d4aaabbd6f`
observerer `69e9ffcb0531d2ce1074dbd45332e05855570674` og matcher 20/20
nyeste fag-digester; ingen konkurrerende sync-gren skal opprettes. Gjennomgå
og integrer eksisterende sync-kandidat etter dens egne porter. Atlasenes
faglige enheter skal kartlegges mot kanoniske entiteter, begreper, påstander
og kilder; samme påstand gjenbrukes, ulik tid/metode/scope/epistemisk status
må bevares. Ingen prosent for universell dekning eller parallell kanon.

**Neste produktmål: én privat pilot med 48 nye tilfeller.** Fagområdene
foreslås politikk, vitenskap, historie og psykologi, 12 tilfeller per fag.
De nåværende 296 Fagverk-kandidatene dekker fire kapitler i bare to av
fagene; historie og psykologi krever tilsvarende reell kildegjennomgang.
Bruk eksisterende tilknytnings-, kilde-, review- og samtalemotorer; velg et
lite rettighets-/faglig avklart sett før lokal kjøring. Per fag: direkte
forklaringer, samme/different scope, motbelegg og alternative forklaringer,
ukjent årsak og revidert kilde, hukommelse/oppfølging. Frys 48 nye tilfeller
og rubric før endelig kjøring, to uavhengige blinde vurderinger og tredje
ved uenighet som eksisterende protokoll krever. Ingen fiktiv godkjenning,
ingen train/holdout-lekkasje, ingen ensidig produktgodkjenning fra CI.
Gjennomfør hel samtale fra spørsmål til begrunnet ny forståelse, kildeaudit,
eksplisitt review, hukommelse og senere revisjon; Micro-output må bedømmes
separat fra kildeporten. Bruk Gjerde kyrkje-eksempelet først når faktiske
kilder og deres avgrensninger er hentet; ikke anta at årstall faktisk er
motstridende. 

### Første konkrete private pilotforberedelse, 25.12 kl. 13.24

To nye faktiske Fagverk-fag er klargjort med eksisterende `source_review`.
Psykologis eldre `history_go_fagverk_chapter_claims_v1` har ikke eksplisitt
verified-status/used_in, og historie bruker to separate kanoniske fagregistre.
De kan nå inventeres i **pending-only** metadata med låst kilde, faktiske
påstands-ID-er og kilde-ID-er. Ingen opprykk til det opprinnelige verifiserte
chapter claim contract. Både `approved_export` og direkte teksteksport
avviser pending-registret; tidligere streng kildeport er uendret. Historiske
moduler uten avsnittsspor får ikke oppdiktet belegg. Intern stedreferanse
registreres som egen uavklart locator, ikke ekstern beviskilde.

13 kildeblobs fra History Go aec5bae7ea4b8bede0ce881893cea1d3895487d7
(9 moduler, 4 registre) ble rehashed. 129 nye uavklarte kandidater (90
avsnitt, 39 begreper, 105 claim-forekomster) kommer i tillegg til de 296
fra politikk og vitenskap. Sju varselforekomster skyldes manglende lokale
modulkilder i 1814-kapittelet; én er en intern stedreferanse til UiO som
finnes ved låst revisjon, men ikke kan behandles som selvstendig ekstern
fagkilde. Ingen godkjent eksport. Seks nye stikkprøver mot Stortingsarkivet,
Harvard, Leipzig og Petersen/Posner: fem innen scope støttet, én delvis
(Wundts metodefokus); kildetekst, rettigheter og redaksjonell godkjenning
beholdes separat. 85/85 lokale knowledge-tester besto.

48 **utviklingskandidater** med konkrete spørsmål, oppfølging og eksakte
kildelokatorer (12 per fag) er skrevet privat. De er ikke et godkjent eller
uavhengig holdout. Uavhengig evaluator må velge/frystille nye godkjente
kilder og spørsmål uten overlapp, i tråd med protokollen.

Den eksisterende EchoNet #1318 lokale pilotkjeden, med 17/17 egne tester,
ble kjørt med fire in-memory, uttrykkelig merkede utviklingsfixturer:
politikk, vitenskap, historie og psykologi. Fire første sammenligninger
kunne forankres og manuelt vurderes; tre av fire fullførte oppfølging,
isolert draft-hukommelse og tilbakekalling. Vitenskapens nye, relevante
formulering falt utenfor leksikalsk relevansscore, selv med eksplisitt valgt
tidligere påstand. Behold automatisk retrieval- og alle produksjonsporter;
neste steg er en trygg eksplisitt manuell review-vei for valgt prior med
lavt ordtreff, ikke automatisk godkjenning eller blind utvidelse av ranking.
Dette var ikke en Micro-generert innsikt og ikke det komplette ekte
48-tilfellers forsøket. Ingen aktivering eller varig lagring er gjort.

### Felles pilot – faktisk lokalt oppslag, kontrollert oppfølging og Micro (25.12 kl. 13.43)

Det eksisterende opptaket har nå en eksplisitt lokal-only brukstillatelse:
`source_review local-retrieval --pair SOURCE REVIEW`, med
`--fagverk-pair SOURCE REVIEW CLAIMS` for kapittelregistre og
`--historical-pair SOURCE REVIEW CLAIMS SOURCES` for historie. Hver
valgt post må ha separat faktisk lokal bruks- og faglig godkjenning,
navngitt reviewer/rettighetsgrunnlag, verifisert record-ID, kanonisk
faktareferanse og kildehash; trening og redistribusjon må være uttrykkelig
false. Offentlig og upersonlig materiale, ingen automatiske rettighetsvalg.
For eldre registrene i historie/psykologi kreves i tillegg eksplisitt
`legacy_claim_sources_reviewed:true` for avsnitt, identiske registerbytes
og ingen uavklarte kildeproblemer. Dette blir separat lokal
redaksjonell kildeproveniens, aldri et oppkonstruert verified/used_in-register.
Gamle uavklarte eller endrede rader, interne stedskilder og manglende
modulhenvisninger holdes tilbake. Opprinnelig treningseksport avviser disse
rettighetene, og lokale rader kan ikke passere den ordinære normaliseringen
eller tokenizer/trainer.

`aha-local-retrieval-v1` er en låst source-only pakke med bare
`retrieval/search.jsonl`. Samme canonical fact/deduplisering og
kilde-/svarevaluering gjenbrukes; ingen train/val/test/exam. Start eksisterende
lokale webserver eksplisitt med `--local-retrieval`. Modeller, demomoduser,
fjernbeta og uautoriserte kunnskapsgrafer avvises for denne pakken. De
eksisterende oppfølgingsfunksjonene kan gjenspille nøyaktig tidligere
grunnlag og sammenligningspar; manglende mekanisme gir avståelse, ikke
syntetiske øvelsessvar. Kontrollsummer og belegg sjekkes på nytt. En
egen markering viser at originale redaksjonelle sammendrag er sammendrag,
ikke ordrett ekstern kildetekst eller uavhengig sannhetsdom.

Faktisk lokal HTTP-pilot på fire originale, korte redaksjonelle
faktasammendrag med ekte Stortinget-, EU-kommisjonen-, Stortingsarkivet- og
Harvard-kilder, knyttet til eksisterende scoped Fagverk/source claim-ID-er
(parl-03, vit1-03, formannskapslovenes statstilsyn og fti-02). Alle fire ga
direkte svar, reproduserte samme kildereferanse og avsto fra ubelagt
årsaksforklaring. To-kilders replay bestått, modellutkast avvist. Den
første flersetningsvarianten av notatene avsto korrekt; de knappe,
fullstendige én-setningsnotatene passet den eksisterende kontrollerte
definisjonsregelen. Denne testen brukte egne formuleringer, ikke det
uavklarte Fagverk-korpuset. Ikke 4/4 generell forståelse eller den formelle
uavhengige 48-testen; ingen nye kanoniske Knowledge-ID-er, ingen opptak av
de 425 uavklarte kildekandidatene. Kildebasert oppslag og Micro-læring
er fremdeles separate kvalitetsmål.

Micro: faktisk fire matchede 180-stegs CPU-forsøk (720 steg), to seeds,
eksisterende 511 617-parameters Ranker, samme parvise treningsbatcher
og train-only tokenizer; vanlig CE mot CE + samme-kandidat-på-tvers-av-
kilde-kontrast. Ny 48-spørsmåls/24-gruppers forfatterlaget utfordring
frosset før trening (ikke brukt i datagrunnlag eller valg).
Seed 42: 27/48 og 6/24 hele par i begge armer, begge valgt steg 0.
Seed 43: 20/48 og 2/24 mot 22/48 og 4/24, begge valgt steg 20.
Kontroll uten tekst 24/48 og 0/24 hele par. Ikke tilstrekkelig robust,
ingen produksjonsmodell valgt. Vurder videre kildeankrede rolle- og
premissetiketter og avgrenset generativ læring før flere like
rangeringseksperimenter; den nye utfordringen skal ikke bli treningsdata.

EchoNet #1318: lokal eksplisitt manuell sammenligning av nøyaktig én
valgt, godkjent tidligere innsikt ved null ordtreff. Ingen automatisk
relevans eller klassifisert konflikt; fortsatt eksplisitt menneskelig
gjennomgang, eksakt kilde og kilde-/samtykkereplay i økten.
Automatisk watcher avviser manuelle nulltreff-pakker, rekkefølge og
rangering uendret. Det konkrete vitenskapelige oppfølgingsproblemet
er dermed løst for manuell gjennomgang, men semantisk retrieval uten
ordtreff er ikke automatisk løst. Det historiske produksjonsbeviset
i #1304 er ikke endret; begge kandidater fortsetter som drafts.

### Existing Religion university collection: article-backed intake (26 December 2026)

The canonical 12-area Religion university collection uses standalone
article files, not a generic Fagverk module. Reuse the existing
`source_review prepare --adapter fagverk` lane with the pinned article,
its area claim ledger (`--claim-registry` and explicit
`--claim-registry-path`) and the existing canonical Religion source-registry
index (`--source-registry`). This stages claim identity, scoped bibliographic
metadata and hashes of the specifically linked article sections. It neither
copies source prose to a corpus nor manufactures a new Knowledge identity.
Hypothetical teaching cases are excluded from the factual review bindings.
The upstream editorial completion flag does not constitute independent
factual review, redistribution rights, training rights or local retrieval
approval. Export and local retrieval explicitly reject this schema.

A pinned metadata-only run against History-Go revision
`26e6d3ce7c94712d845077f194253bc08edfbcb6` verified all 85 input Git blobs
(72 articles, 12 claim ledgers and the existing source registry).
71 articles produced 426 pending claim records. One article,
`majority_minority_power_and_discrimination`, is held: claim `lim-025`
refers to `src-rel-jenkins-social-identity`, an area-registered source that
is missing from the article's declared source IDs. All six claims in that
article remain held until an editor resolves the binding. This is an evidence
scope check, not a claim that the source or the article is false. No content
has been approved, imported, served, trained or newly canonized.

### Litteraturvitenskapelig fagpakke – kanonisk kildeinntak (26. desember)

Den eksisterende `literature_intake.py` behandler eksterne tekstarkiver og litterære dokumenter. Den er ikke en adapter for Fagverkets egen vitenskapelige pakke. Den eksisterende `source_review prepare --adapter fagverk` gjenbrukes derfor for den presist avgrensede stien `data/fag/litteratur/litteraturvitenskap_canonical_v1/foundation_texts/<chapter>/<module>.json`. Les den faktiske pakkeindeksen (`--academic-index`), kapitteldeskriptoren (`--chapter-descriptor`) og den lokale påstandsledgeren (`--claim-registry`). Fag, kapittel, modulsti, oppgitte emner, avsnittsbinding, kildeidentitet og HTTPS-proveniens kontrolleres. Påstandsidentiteten er kapittellokal; samme lokal-ID i to kapitler blir aldri til samme faktum uten selvstendig identitetskontroll.

Direkte kontroll av samtlige 141 GitHub-blobs ved History-Go `26e6d3ce7c94712d845077f194253bc08edfbcb6` (én indeks, 28 kapitteldeskriptorer, 28 ledgere og 84 moduler) ga 28/28 dekkede kapitler, 168 emner, 1 290 avsnitt med 1 348 kilde-/påstandsbindinger til alle 1 344 kapittelavgrensede påstander; 385 kilderader. Ingen moduler holdt på strukturelle kriterier. Fire påstander forekommer i mer enn ett avsnitt; disse er ikke fire nye fakta. 336 workedExamples/commonMisconceptions er holdt utenfor den faktuelle køen. Kandidatene inneholder hash, kildeproveniens og lokal claim-ID, ikke avsnitts- eller påstandsprosa. Status "verified" i oppstrømsdata er ikke faglig, juridisk eller kanonisk godkjenning i AHA. Schema- og stiporten avviser alle forsøk på autogodkjenning, direkte eksport, lokal svaraktivering eller trening. Ingen nye Knowledge-ID-er opprettes.

Lokale tester omfatter riktig pakke, kapittel- og ledgeridentitet, duplikater, manglende kilder, sikker URL, forfalsket godkjenning og avvisning av bytte av schema. Eksisterende litteraturarkiv, Religion, streng Biologi og øvrige eksportregler beholdes.

### Kildeavgrensede litterære dokumenter i samtalen (26. desember)

Den eksisterende direkte svarruten krevde konseptdefinisjon også for et kildebehandlet dokumentnotat. Et historisk dokument er ikke en definisjon. Behold den strenge konseptporten, og la de allerede lokale, eksplisitt gjennomgåtte spørsmåls- og avsnittsrutene akseptere claim-supported originalnotater bare når hver kildebinding oppgir en faktisk registrert kanonisk avgrensning, identisk på tvers av kildebelegg, eksplisitt kildeplassering og gjennomgått fullstendig avsnitt. Ingen generisk synonym- eller produksjonsaktivering. Eksakt spørsmål, kildebelegg og avgrensning kontrolleres og gjenavspilles; kollisjoner, forfalskning og manglende gjennomgang avvises. Ved oppfølgingen «Hva kan kilden ikke fastslå?» skal den eksisterende avgrensningsruten brukes, ikke en ny motor.

En separat lokal prøve med tre selvskrevne redaksjonelle notater undersøkte forskjellen mellom førsteutgavens avslutning av Et dukkehjem (1879), det alternative manuskriptet (1880) og Ibsens egen forklaring i brevet til Nationaltidende 17. februar 1880. Kildeplasseringen ble kontrollert i Henrik Ibsens skrifter; den eksisterende tematiske Knowledge-identiteten ble bevart. Før rettelsen svarte ruten direkte på 0/6 eksakt gjennomgåtte formuleringer; etter rettelsen 6/6, tre kildeoppfølginger og tre kildeavgrensninger. Tre forfalskede ankere og tre uavklarte spørsmål fikk ikke et sikkert svar. Ingen prøveinnhold er kanonisert, aktivert i produksjon eller lagt i treningsgrunnlaget. Den permanente testen bruker syntetisk verkstedlogg, ingen av disse kildeutdragene.

### Teknologifagets faktiske Knowledge-kvalitetsport (26. desember)

Direkte revisjon av den eksisterende aktive teknologipakken
`data/quiz/teknologi/teknologi_subject_pathways_v1.json` ved History-Go
`5b6c435606a6ba66d2e4e7a2466407e923142b36` (Git-blob
`f07ac32d2d66497d69130b01b8140afdc0277528`) fant 12 fagforløp og 60 spørsmål.
Alle 60 har korrekt svar i første posisjon i kildefilen (uavhengig av
eventuell visningsblanding). Alle 60 Knowledge-felter består av samme
instruksjonsmal som navngir et anker og et kunnskapsobjekt, men ikke
selve faktapåstanden. De eksakte 56 eksisterende primære Knowledge-ID-ene
er faktisk til stede i den låste kanoniske registerversjonen; fire ID-er
brukes av to faglig forskjellige spørsmål hver. Kilde- og returpekerne
er formelt gyldige, men dette er ikke semantisk identitet eller godkjent
læringstekst.

Den eksisterende canonical_review_preflight holder nå den presise
instruksjonsmalen både i kilde- og kanonisk claim-felt, uten å blokkere
andre legitime begrunnelser. Eksport av et slikt valgt Knowledge-felt
avvises selv med manuelt utfylte tillatelsesflagg. Lokalt på de faktiske
60 spørsmålene: 60/60 strukturelt klare før, 60/60 holdt etter. En
separat redaksjonell kandidat har balansert svarposisjoner 20/20/20 med
uendrede spørsmål, svar, alternativer og identitetsreferanser. Ti
kildeavgrensede fagforklaringer er foreslått for design og mekanikk,
inkludert COP-ankeret som feilaktig viser til sykkeldrivverk, og de fire
delt-ID-gruppene er lagt til i den manuelle identitetsrevisjonen. Ingen
quizdata, kilder, Knowledge-ID-er eller modellvekter er endret i
produksjon. Revisjon, eksplisitte kilde-/ankerbindinger og kanonisk
identitetsbeslutning må gjennomføres før import eller trening.

### Filosofi: eksisterende artikler og kildeavgrensede argumenter (26. desember)

Direkte etterkontroll av History-Go `5b6c435606a6ba66d2e4e7a2466407e923142b36`
fant 68/68 eksakt låste filosofiartikler, 428 lokale claim-ID-er og 1 554
tekstparagrafer (indeksen har en eldre deklarasjon om 1 534). Fagets
eksisterende artikkelindeks angir 20 kapitler og 110 kilder. Alle 68
artikler bruker samme kildebunt for samtlige claims i den enkelte
artikkelen. Det er artikkelnivåproveniens, ikke presis kildeplassering
for hver påstand. Fire lengre standardsetninger forekommer i alle 68
artiklene. Alle disse forholdene krever redaksjonell vurdering; en
repetisjon er ikke alene bevis for faglig feil.

Gjenbruk `source_review prepare --adapter fagverk` med eksisterende
`filosofi_article_registry_v1.json` som claim-registry-argument og
`filosofi_sources_v1.json` som source-registry. Identitet, kapittel-
eierskap, metadata, kilde-URL og artikkelavgrensning kontrolleres.
Kandidaten beholder claim-ID, claim-type, hash og registrert
kildeproveniens. Probleminnramming, posisjonsrekonstruksjon, innvending,
metode og normative argumenter er ikke automatisk faktapåstander.
Ingen avsnitt får fabrikkert påstandskobling. Alle 1 554 avsnitt, og
definisjonene, holdes utenfor godkjent tekstimport inntil en faktisk
faglig, rettighetsmessig og kanonisk vurdering. Ingen ny ID, trening,
lokal svaraktivering eller produksjonsaktivering. Strippet metadata og
forfalskede godkjenningsflagg omgår ikke schema-porten.

### Medisinuniversitetet / Helse – kildegransking med eksisterende sikkerhetskontrakt (26. desember)

På History-Go `5b6c435606a6ba66d2e4e7a2466407e923142b36` ble 85 faktiske
Git-blobs etterkontrollert: tolv kapitteldeskriptorer, tolv claim-ledgere,
48 moduler, tolv spørsmålsregistre og den eksisterende blokkerende
`data/fag/helse/clinical_safety_contract_helse_v1.json`.
Det er 384 tekstparagrafer og 384 unike kapittelbundne claims, 172
kilderegistreringer og 96 spørsmål merket general_non_individualizing.
Alle tekstparagrafer har eksplisitt claim-referanse, men 64 fra eldre
moduler har ingen egen paragraphId. Behold da seksjons-ID og posisjon som
kildelokator, ikke opprett en kanonisk avsnitts-ID. 68/384 claimbindinger
refererer en kilde som ikke også står i den aktuelle seksjonens source_ids.
Dette er et konkret kildesporingsavvik, ikke i seg selv en motbevist
påstand. Kildenes faglige støtte og sikker avgrensning må granskes.

Bruk eksisterende `source_review prepare --adapter fagverk` på Helse-moduler
med `--claim-registry` (kapittelets eksisterende ledger),
`--source-registry` (den eksisterende blokkerende sikkerhetskontrakten)
og `--chapter-descriptor`. Valider kapittel-/moduleierskap, emner,
claim-/avsnittslister, kildelokatorer, HTTPS, kildeforhold og
sikkerhetskontrakten. Svarobjektet er metadata-only med uavhengig
faglig/klinisk avgrensningsreview, rettigheter og kanonisk identitet som
gjenstående porter. Ingen rå helseprosa eller quizoppgaver importeres.
Eksplisitt schema- og stipassasje sperrer både vanlig og lokal eksport
selv om noen fjerner review-markøren eller forsøker å sette godkjenningsflagg.
Ingen individuell diagnose, prognose, triage eller behandlingsråd.
96 spørsmål holdes utenfor dette kildeinntaket.

En separat privat redaksjonell revisjon av alle åtte avvik i
epidemiologikapitlet skiller data, design, assosiasjon, årsak og statistisk
signifikans. Den gamle 2. januar 2024 Harvard-PDF-lenken returnerte en
forfatters profil ved kontroll; oppdatert forfatterhostet bokutgave og
primær metodologisk publikasjon er forslag til versjonert kildeproveniens.
ASA-prinsippene avgrenser p-verdi fra effektstørrelse. Åtte eksisterende
claim-ID-er gjenbrukes, alle 32 i kapitlet bevart, 387→666 ord i de åtte
reviderte avsnittene; eksisterende vurderings-ID-er og svaralternativer
bevart. Ingen kildealiaser registrert og ingen faglige porter frigitt
uten uavhengig review.

### Film & TV – faktisk Fagverk-kobling (26. desember 2026)

Ved kildecommit 5b6c435606a6ba66d2e4e7a2466407e923142b36 er
17 kapitler, 63 moduler, 172 seksjoner, 666 avsnitt, 663
claim-identiteter og 416 kildeoppføringer kontrollert mot de faktiske
kildedokumentene. De to eldre kapitlene dekker 38 emner på kapittelnivå
uten eksplisitte seksjonsemne-ID-er. De 15 nyere kapitlene dekker 154
emner på seksjonsnivå. Dette gir 192, ikke 180, emner. 92 avsnitt i
stedsetikk- og arkivkapitlene bruker en enkelt streng som claim-referanse;
den beholdes som kildeformat og tolkes som én ID. Alle 663 claim-ID-er
har direkte avsnittskoblinger, verifisert upstream-status og registrerte
kilder. Det er ikke en uavhengig godkjenning av sannhet eller rettigheter.

Gjenbruk `source_review.prepare` og `historygo_text.film_module_pending`
med `--adapter fagverk --claim-registry --chapter-descriptor --academic-index`.
Kapittel- og moduleierskap bindes mot eksisterende Fagverket-register
og claim-ledger; seksjon/emne, claim-plan, brukt-i, original
tekstfingeravtrykk og kildeproveniens kontrolleres. 418 øvrige
læringselementer holdes utenfor denne avgrensede gjennomgangen.
Det siste kulturarvkapitlet er registrert med moduleFiles og primaryDomainId,
men mangler emne_ids i selve hovedregisteret. De 12 ID-ene i
kapitteldokumentet er dokumenterte, men indeksavviket får eksplisitt
hold i alle fire berørte moduler inntil det kanoniske registeret
samordnes. Ikke opprett nytt fagregister.

Denne forbindelsen gir en gjennomlysbar redaksjonell kø, ikke nye
Knowledge-ID-er eller godkjente treningsdata. Film-kandidatene fra
History Go #8165 beholdes adskilt fra denne kildeverifikasjonen.
All vanlig eksport og lokal svaraktivering sperrer Film-pending
både på kildesti og gjenkjennelig kildestruktur. Godkjenningsflagg
kan ikke omgå sperren, og gamle sekjsoner gis ikke oppdiktede emne-ID-er.

#### Samordning med eksisterende kapittelregistre

Filmkulturarvets hovedregisterrad bruker med hensikt kapittelfil som
emneoppløsning: `scripts/audit-film-tv-holistic-completion-v1.mjs`
løser slike rader via det kanoniske kapitteldokumentet når emne_ids ikke
gjentas i hovedregisteret. AHAs Film-review bevarer en eksplisitt
`topic_owner_resolution=canonical_chapter_fallback` når eksakt kapittel,
moduleFiles og kildebrief stemmer. Dette er en dokumentert kompatibilitet,
ikke et hull på 12 emner eller en ekstra faglig sperre.

Filosofi: de 20 faktiske kapitteldokumentene og 68 artiklene fra samme
pinnede HG-revisjon er sammenholdt. 54 artikler har ulike claim-ID-er i
artikkel og kapittelsammendrag; 112 artikkel-ID-er savnes i summen av
tilhørende kapitler, mens 106 eldre kapittelsammendrags-ID-er ikke finnes
blant de nåværende artikkelclaimene. 14 artikler har eksakt samsvar.
Eksisterende artikkelregister og 428 artikkelclaim-ID-er beholdes.
`source_review.prepare(..., chapter_descriptor_raw=...)` utvider
den samme redaksjonelle artikkelgjennomgangen med eksplisitt
kapittelfingeravtrykk, eierskapskontroll, samsvarende ID-er og differanser.
I den enkelte artikkel vises claim som present eller article-only,
og gamle kapittel-ID-er beholdes i separat diagnoseliste uten alias.
Eldre kall uten kapitteldokument merkes not_checked, ikke bestått.
Ingen automatiske erstatninger av method/limit med distinction/reply,
ingen kanoniske ID-er allokeres eller slettes. Samordning må undersøke
tidligere semantikk og referanser før eventuelle aliaser.

### Kildebundet samtale over flere faktanotater (26. desember 2026)

En privat, faktisk kildekontroll med fire etablerte Litteratur-Knowledge-ID-er
om Alf Prøysen (fødselsdato, fødested, romanutgivelse og ærespris) viste
at eksplisitte spørsmål fungerte, mens tre naturlige oppfølgingsspørsmål
med pronomen eller referanse til romanen ikke ga et direkte svar.
Prøysenhusets offisielle biografi og Kulturdirektoratets vinnerliste
underbygger de fire eksisterende enhetene. Det ble ikke opprettet nye
kanoniske fakta eller brukt sangtekster, musikk eller tredjeparts
kildetekst i treningsdata.

Den eksisterende `local_editorial_summary` kan nå registrere en avgrenset
`reviewed_followups`-liste for et komplett lokalt gjennomgått notat:
eksakt oppfølgingsspørsmål, eksplisitt gjennomgått målspørsmål og
eksisterende mål-claim-ID. Identiteten til den forrige kilden
etterprøves ved å kjøre den opprinnelige uthentingen på nytt. Alle
proveniensbindinger må gi samme eksplisitte forbindelse. Målspørsmålet
må deretter bestå den eksisterende exact-reviewed-local-question
selektoren og revisjon av kildebelegget, og referere til den
gjennomgåtte identiteten. Samtalens kildeanker skifter til det
nye notatet først når dette er verifisert. Klientdata, løs tittel-
likhet eller en isolert pronomenfrase er ikke grunnlag for å velge
en annen kilde. Ukjent, tvetydig eller manipulert forbindelse
fører til avståelse; nåværende trening og produksjon sperres uendret.

I den private piloten består 7/7 tverrfaktiske oppfølginger
(3 fra samme startanker og 4 i én sammenhengende spørrekjede),
13/13 direkte kontroller, 4/4 kilderepriser, 4/4 kildebegrensninger,
5/5 manipulasjonskontroller, 1/1 siste kilde i kjeden og 4/4
spørsmål uten gjennomgått svar. En synlig kildeliste ved et
ubesvart spørsmål er ikke et direkte svar. Piloten er
utviklerkonstruert, ikke en uavhengig test av fri språkforståelse.
Ingen lokale notater eller eksterne tekster er publisert eller
ført inn i treningsgrunnlaget.

### Reviewed direct answers without concealing the source boundary (2026-12-26)
Local editorial summaries may explicitly register a subset of already-reviewed questions as `reviewed_direct_questions`. This is not an inferred answer, synonym expansion, model-generated paraphrase, or a training permission. The existing exact-question selector now separates the full substantive prefix from an independently designated complete `reviewed_limit` suffix. It may not delete any intervening sentence, strip qualifiers within a sentence, or select an arbitrary excerpt. Every citation must independently license the same question and exact split; missing or contradictory declarations prevent a direct answer. The entire original note and citation identity remain in the evidence and the existing answer audit replays extraction and candidate selection. The UI displays the exact limitation next to the answer, not just behind the expandable source panel. Unannotated questions retain the existing full-paragraph behavior.

A private MUNCH pilot used four existing reviewed Knowledge identities (museum opening in Bjørvika, museum opening at Tøyen, architecture, and testament) and individually inspected public institutional/project sources. Before/after: 13/13 direct calls and 4/4 cross-fact follow-ups both grounded, with concise answers only in the explicit annotated trial. 4/4 source replays, 4/4 limitation requests, 4/4 forged anchors rejected, and 4/4 unsupported questions refused. The architecture note had two agreeing source bindings. Actual Chromium web checks at 390×844 and 1440×900 confirmed the exact boundary visibly displayed, full evidence expandable, cross-fact navigation, and limit follow-up without overflow. This proves bounded source presentation on local original notes, not independent semantic understanding or approval of the underlying corpus for publication or Micro training.

### Psyko / Fagverket: existing topic articles and shared chapter claims (2026-12-26)

The actual History Go psychology articles already have canonical emne identities. The existing source-review adapter now inventories their article-level claim links over the complete set of six chapter claim ledgers, with the original claim-owner chapter and source-locator provenance. A repeated source ID for the same document may retain different chapter-local locators, but a conflicting document identity is rejected. Claims must resolve in their owner ledger; articles and theory/researcher sections may not escape their explicit source sets. Cross-chapter reuse is not a reason to allocate a new claim or copy the ledger.

Pinned History Go revision 5debb481c72fc2a783a526b8a313d47d1349cc79: all 58 articles loaded via the real `source_review.prepare` path; 288 article/claim bindings correspond to 157 distinct existing claim IDs, 25 are cross-chapter, and 121 have no explicit theory/researcher prose binding. The full ledger inventory has 162 unique claims. The latter 121 references require editorial work: an article-level ID does not establish that a particular paragraph is independently supported. Hypothetical scenarios and unbound definitions, background, methods, limitations and learning questions are retained by digest but are not exported as facts. Internal place locators are held for separate verification. All article candidates remain review-only: no approved corpus, no local retrieval activation, no canonical write, no Micro training. This also applies if approval flags are artificially toggled. The next step is revising the existing article owners and connecting Psykoakademiet lesson references to those same supported claims; the 111 missing explicit claim/source IDs are not evidence of missing knowledge.

The next step is now wired into the same `source_review.prepare` entry point: a psychology article may receive the existing, fully locked canonical Knowledge snapshot, not an additional registry or generator. Biology and psychology share the same exact NFC claim preflight. The snapshot must match the source revision; candidate identities preserve the existing unit status (including draft) and never allocate or approve an ID. Re-reading all 58 articles and six ledgers at History Go revision ca391499381ded81485852b845dd4c96a58d73c9 gave byte-identical 64/64 files against the previous pinned source. The actual locked snapshot loader read 13,857 units across six registries; 288 article/claim bindings went through the actual adapter with zero exact existing-canonical-claim matches. The separate exact-generator probe over 162 underlying chapter claims also found zero normalized matches or collisions; four weak lexical candidates are not semantic matches. Only six psychology Knowledge units exist in the snapshot, all draft and assigned to the same stress topic. Their own source metadata records that external evidence was not registered. This is a real integration gap, not absence of psychology content: the 58 Fagverket topics already have 35 primary and 23 related Psyko theory links. Two theory references incorrectly use the IDs of different publications on the same topic, and four absent source bindings have verified same-document matches. Preserve all old claim IDs and source documents, do not promote drafts or automatically allocate the 162 proposals. Canonical identity, scoped evidence, rights and source-owner approval remain separately necessary.

### Two documented counts for the same historical event (2026-12-26)

Exact reviewed local editorial question routing now also supports a bounded
source-report disagreement: each note must explicitly bind a whole
non-negative integer, its unit and its measurement scope to an existing
fact target, and the integer/unit must appear exactly once in the
complete direct-answer prefix. Exactly two eligible, non-competing
answers must share target, group, scope and unit, report different
integers and have disjoint source URLs. Disjoint URLs are not a claim of
independent organizations or independent underlying measurements. The
existing answer audit replays both complete evidence bindings, refuses
a fabricated value, and never sets factual truth verified. Two identical
integers in different formats, different measurement scopes, repeated
source URLs and additional competing notes do not become a conflict.
Follow-up difference calculation, source limitations and source replay
reuse the existing comparison context and exact evidence hashes.
A forged context, unsupported causal interpretation or missing
reviewed question must not become a grounded answer.

The private History Go Ullevaal pilot used six pre-existing Knowledge
targets and their quiz references, with seven original local editorial
summaries. The five bounded direct facts concern opening, first
international match, men's cup final venue, women's European
Championship finals, and the specific 2026 men's cup final ticket
capacity. For the sixth target, NFF's historical account reports
37,096 spectators, while the NFF match database for Norway–Denmark
in September 1949 reports 37,000. The exact reported difference is
96 spectators. Neither source as inspected establishes which is
more accurate or how the discrepancy arose. The existing historical
quiz answer is therefore a review target, not silently overwritten.
The stadium's technical capacity and event-specific NFF capacity
are different scopes, not a conflict pair. The evidence is bound
to original local summaries for review, with training and redistribution
disabled; no canonical knowledge write or model activation.

The private HTTP pilot passed 40/40 bounded developer checks:
17 direct (including five sequential calls), seven source limitations,
seven source replays, one same-scope disagreement, one difference,
one pair limitation, one pair replay, one rejected forged anchor,
four unsupported questions. The local full Micro web suite ran 150
tests, 148 passed and two skipped. These are not independently
generated language-comprehension scores. Browser execution on the
local environment is pending because its Chromium wrapper lacks the
actual browser binary; CI must independently verify browser execution.

### Third reported value: preserve the whole scoped group (2026-12-26, follow-up)

Further review found the Danish FA's official match record, which independently identifies the date, opposing teams, venue and result, and reports a third attendance value of 38,085. The Norwegian match record names Oslo rather than the individual stadium; the DBU record names Ullevaal. NFF's historical 37,096 and match database 37,000 are still retained. The observed span of the three values is 1,085 spectators. No claim has been made about which number is true, why a discrepancy exists, or whether the historical pages share an underlying count.

The follow-up candidate generalizes the existing report-conflict selector from two to a bounded complete group of two to eight exact reviewed records. All target, scope and unit identities must match. All URL sets must be mutually disjoint and at least two reported integer values must differ; agreement by a majority is not a truth decision. A third unannotated, competing-scope, or unsupported record prevents the group; an over-limit group must abstain, not truncate. Full evidence and report values are replayed. The comparison context binds all evidence hashes; partial replay is rejected. A multi-value question about the numeric difference reports the minimum-to-maximum range, not an unlabeled pairwise difference; directional comparisons without two identified sources abstain. Exact cause follow-ups preserve the complete evidence and distinguish unresolved possible explanations from confirmed mechanisms. Suggested checks seek original counting records, measurement definitions, and corrections; none is claimed to exist or to resolve the disagreement. Each source's reviewed limitation remains explicit.

The extended official-source private HTTP pilot passes 45/45 checks (18 direct/cross-fact calls, eight individual limits, eight individual source replays, and eleven other group/abstention/forgery checks). The actual local retrieval corpus remains non-training, non-redistributable, and not activated. The extended synthetic browser fixture and Chromium/WebKit smoke assertions cover all three reports, range, source limits, unresolved cause, replay, and no overflow. Local browser binary is unavailable; the new browser assertions require CI verification. The existing History Go quiz and Knowledge target are unchanged pending source-owner review. The short original Ullevaal book is an editorial candidate, not an already-approved corpus.

### Editorial scope is not academic evidence (2026-12-26, next review)

The six exact History Go Knowledge registries at revision
`ca391499381ded81485852b845dd4c96a58d73c9` contain 13,857 existing IDs.
A conservative editorial screen found 242 units with explicit
game/authoring context, local story attribution, generator-rule
provenance, an editorial note or a still unresolved citation
marker. 144 have upstream status `reviewed`, 98 `draft`.
These are review candidates, not 242 independently adjudicated false
statements. A sentence about what a game story depicts can contain a
valid historical core, but it is not automatically a freestanding
factual claim. Product-specific tutorials remain useful in the game;
none of their original IDs are renamed or removed.

The existing quiz source-review adapter now records editorial-scope
flags in the pending queue, and the exact canonical preflight checks
both the raw question/explanation and the resolved old claim's own
provenance. The existing general quiz training export recomputes delivery
context on the original pinned source bytes rather than trusting an
edited review flag. Explicit production instructions and metadata cannot
be exported as factual quiz explanations. References to fictional
stories in actual literary analysis, or the use of a player in a real
sports rule, do not alone trigger a hold. A mere match to the screen
does not determine factual truth, authorization or a replacement ID.

Actual source preflight on 23 exact GitHub quiz blobs, 500 questions:
194 have editorial-context flags; 269 have at least one hold including
other existing reasons; 231 remain ready for factual review only. All
115 initial manual keyword candidates linked to held questions.
Source and old IDs remain untouched. The private editorial follow-up
reuses the original MET and Norsk Teknisk Museum places and stories,
with authoritative institutional history and method sources. Both
original sets contain 18 questions, all originally first answer slot;
12 scoped editorial revisions retain their original primary Knowledge
IDs and correct answers; 24 remaining questions retain their game or
conceptual identity and await further subject-matter review. Actual
current MET contact address is separately scoped from the historic
Blindern building. No place coordinates, canonical claims, active quiz
or model training permissions have been changed.

Local targeted quiz/source tests: 51 pass. Full Knowledge suite: 868
tests, 850 pass plus the identical 18 pre-existing local worktree
privacy-guard errors (no guard changes). Production CI required.

The two original place stories were expanded in the private candidate
from 142 and 147 words to approximately 1,000 and 968 words,
respectively. The separate readable educational chapters total 2,639
words, with institutional sources and explicit limitations. All 36
quiz IDs and primary/positional Knowledge IDs were replayed against the
existing exact `splitClaims`/`stableId` generator functions; 36/36
retained their claim counts, old identities and correct answers. The
proposed answer placement is 6/6/6 in each 18-question set rather
than 18/0/0. The unrevised game-dominant questions are not academic
approvals. The existing source links and story relationships are
retained; tests do not prove the complete production book is approved.

A private pilot on seven individually inspected official-source notes
for MET and Norsk Teknisk Museum uses existing reviewed Knowledge target
IDs and original editorial summaries. 41/41 bounded HTTP checks passed:
21 directly scoped or chained answers, seven source limitations, seven
source replays and six unsupported queries without fabricated answers.
The narrower Henrik Mohn statement is first director rather than the
unverified superlative "first professor in Norway"; the existing draft
Kjelsås date target and current MET office address were deliberately
not enabled by attaching them to unrelated Knowledge IDs. No new
training corpus, canonical write, or production retrieval was created.
Full web regression: 153 tests, 151 pass and two skips.

### Calendar-year reports with distinct event scopes (26 December 2026)

An integer is not always a count. A historical year can refer to a tradition,
a legal decision, the first documented event, a move, or a later institution.
The existing reviewed local source-report path now accepts explicitly
annotated four-digit calendar years with a source-checked event scope. A
bounded group of distinct source documents attached to the same existing topic
anchor may be displayed together when the event scopes differ, without
labelling the values a factual contradiction or calculating a historical
duration. Both exact source passages and their limitations are replayed; no
canonical or training approval is implied. Count reports retain their original
strict same-scope and same-unit behavior.

Private source pilot: Lisboa Comércio describes Afonso III's specific fair
order in 1273, whereas Visit Lisboa gives 1272 in a general account of the
market tradition. This does not establish that the same event occurred in two
different years. Ask what document and event each date describes, rather than
choosing a date or inventing a reason. Source: [municipal trade history](https://comercio.lisboa.pt/feiras-e-mercados/)
and [Visit Lisboa](https://www.visitlisboa.com/pt-pt/eventos/feira-da-ladra).
The exact question routing and year/scope annotations are editorially supplied;
this is not autonomous discovery of events or independent historical proof.
Existing Knowledge identities remain unmodified, and the private source notes
stay outside the training and publication foundation. Synthetic negative and
browser tests cover same-scope, mixed types, duplicate sources, forged context,
and refusal to turn the year difference into a verified duration.

### Answer fragments are not standalone atomic propositions

A correct answer such as a person, institution, count or date can be a
valuable game response, but multiple unrelated questions can have that same
answer. The reviewed source adapter now conservatively flags an exact answer
fragment where the question supplies the missing subject and predicate. The
canonical preflight checks pinned atomic claims separately from each raw quiz
explanation; rewriting only the explanation cannot approve the old fragment.
The existing export guard recomputes raw quiz editorial flags rather than
trusting an edited review. The original quiz IDs, answer identities and
canonical references remain untouched; the next step is source-grounded
editorial clarification, not automatic ID merging. A fragment classification
is a structural review condition, not a claim that the quiz answer is false.

### Named attribution is not a number (2026-12-26, follow-up)

The source-report comparison path now supports a narrow, expressly reviewed
named-attribution report. A complete local editorial summary must bind an
existing fact target, exact question, explicit event/role scope, distinct
source URLs, and an exact answer-prefix phrase naming the person or people
as the reported performers. The normalized name lists are order-insensitive;
partial overlap is not promoted to conflict, and differing roles or scopes,
mixed numeric/named reports, repeated URLs and incomplete competing records
must abstain. The route compares reported labels, not verified identities or
exclusive authorship. It neither creates canonical facts nor establishes
source independence.

The response preserves the existing evidence audit, replay context and
source limitations. Numeric comparison of names abstains; follow-up questions
about who is right return an unresolved investigation and suggest primary
documentation, role clarification and source revision history. The web
presentation distinguishes names from counts.

A private source review of Stortinget's public historical articles identified
a concrete difference between a general account and a detailed, archival-
referenced account of the material carving of the parliamentary lions.
The existing History Go fact target for the artist who modeled the lions is
not the same proposition. No exact canonical target for the contested
carvers was found in the pinned snapshot; the source review remains outside
the runtime corpus pending archival work, independent review and the existing
canonical identity process. The permanent tests are synthetic, not a claim
that the actual historical disagreement is resolved.

Local named/numeric/year report suite: 20 passed; complete local Micro web
suite: 163 tests, 161 passed and two skipped. Browser execution and GitHub
checks must be verified separately. No production activation or training
approval is implied.

### Local source aliases are not global document identities (2026-12-26)

An exact-byte audit of 53 History Go quiz-set files (1,478 questions) and
six pinned canonical Knowledge registries (13,857 units) found that at
least six historical generator source IDs carry unrelated exact URLs
when resolved against each quiz file's own source mapping. The original
audit matched 499 local label bindings and identified 95 affected
bindings across 79 unique questions. For example, the generic
`oslo_statue` label is used for two different monuments. Keeping a
common artist identity does not make their source documents or claims
identical.

The existing canonical preflight now exposes explicitly matched
source-to-quiz bindings, restricted to the exact pinned revision, local
quiz path and source label. It preserves upstream source IDs, exposes
the unchanged exact URL and hashes the binding and URL separately.
Two different URLs never become one document solely because an
upstream label is shared; two equal URLs can be a review clue, not
proof of independent evidence. Missing source mappings, ambiguous
or invalid URLs, conflicting explicit URL values and missing
canonical reference associations remain reported as pending.

This is a review-only metadata extension. It does not retrieve or
authenticate the sources, settle factual claims, change Knowledge
IDs, rewrite quiz answers, or approve redistribution / training. The
existing identity and editorial holds remain unchanged.

Actual pinned replay: 53/53 files, 1,478/1,478 questions, 790 exact
bindings; 598 questions resolved for source review, 761 with pending
source resolution, 119 without explicit quiz source declarations.
861 unresolved binding entries (not unique source documents) require
review. All 95 earlier colliding-label bindings were replayed with
separate exact-URL identities, and all 57 canonical bare-answer holds
were retained. Existing source ID conflicts are not rewritten.

### 9.37 – strukturert kildeinventar fra eksisterende fagpakke
Den låste History Go-revisjonen har en musikkfaglig pakke med 34 lokale kilde-ID-er og 60 spørsmål med 122 strukturerte kildereferanser. For disse er ikke `source` en liste med tekstaliaser, men en liste med kildeobjekter, og dokumentets `sources` er et katalogregister. Den tidligere porten holdt derfor alle 60 feilaktig som formatfeil. Den eksisterende kildeporten validerer nå eksakt kilde-ID og URL i spørsmål, lokal katalog og tilknyttet Knowledge-unit; dubletter, manglende/opplagt ugyldige eller motstridende URL-er og ugyldige lokatorer gir fortsatt hold. Kildelokator bevares, ingen ekstern innhenting eller faglig godkjenning impliseres. Faktisk replay: 122/122 referanser gir 130 kilde–Knowledge-bindinger, fordi enkelte referanser tilhører to enheter. Totalt 658/1478 spørsmål har metadata avklart for kildevurdering (tidligere 598), 701 avventer fortsatt, 119 har ingen eksplisitt kildeoppføring. Samtlige 790 tidligere bindinger og 57 fragmenthold består; 801 uløste aliasbindinger beholdes. Ingen nye kanoniske ID-er, kildeuavhengighet, eller trenings-/publiseringsgodkjenning.

### 9.37 – Micro: identisk tokenisering med mindre forarbeid
Den eksisterende byte-BPE-tokenizeren gikk gjennom samtlige 1789 merge-regler for hvert dokument, også når paret ikke forekom. Rangert kø av faktisk tilstøtende tokenpar i samme klasse erstatter den gjentatte gjennomgangen. Nye par som inneholder den dannede token-ID-en kan kun oppstå ved senere merge-rang; like rangeringer behandles fra venstre. Utdaterte køelementer avvises. Identiske token-ID-sekvenser verifisert mot den opprinnelige algoritmen på samtlige 2666 forskningsdokumenter (290596 tokens; SHA-256 8ca170056bf0f65b47e493e90f58848a62f8d471ba57f5d0db0944df411f9b38), i tillegg til eksplisitt overlapp, Unicode, tilfeldige lærte merge-tabeller og grensemarkører. Eksempelmåling 4,39 s → 0,040 s for 206 tekstprøver på samme CPU; forbedringen gjelder tekstforarbeid, ikke modellens språkforståelse eller samlet treningstid. Eksisterende tokenizer-format, ordforråd, token-ID-er, checkpoint-identitet og trenings-/publiseringsporter uendret.

### 9.38 – sammenligning av dokumenterte kalenderintervaller
Stensparken har en reell, uavklart redaksjonell kildeforskjell: Oslo byleksikon oppgir 1943 som endelig ferdigstilling, mens kommunens parkbeskrivelse oppgir 1930-årene. Kildene er ikke kanonisert her, og en kan ikke uten videre anta at de sikter til samme hendelse. Den tidligere eksplisitte kildeporten godtok punktår, men avviste hele tiår og avgrensede årsspenn. I eksisterende `reviewed_source_report` aksepteres nå to særskilt gjennomgåtte typer: et helt tiår som «1930-årene» og en eksplisitt lukket årrekke som «1935–1942». Kun et entydig ordrett svaranker, dokumentert målfaktum og angitt hendelsesavgrensning kvalifiserer. Bevar kildens originaltekst; avled inklusiv nedre og øvre kalendergrense uten å finne på et eksakt år. Ulike scopes gir `scope_not_comparable`. Samme avgrensning gir `overlap` eller `non_overlap`, men overlapp er ikke uavhengig bekreftelse, og avvik mellom kilder er ikke bevis for sannhet eller årsak. Udaterte, åpne, omvendte, tvetydige eller for vide intervaller, falske tekstankere, dupliserte kilder og uavklarte konkurrerende kildeoppføringer avvises i denne avgrensede funksjonen. Eksisterende punktår, tall- og navngivningskontrakter er bevart. AHA svarer og følger opp med samme kildegrunnlag; audit gjentar hele utvelgelsen og avviser manipulerte intervallrelasjoner. Ingen numerisk differanse, beregnet varighet, automatisk kanonisering eller reell kildeverifisering. 16 nye syntetiske kontroller inkludert ekte HTTP-dialog; tidligere 20 kildekontroller beholdes. Stensparken er fortsatt en separat kandidat for uavhengig faglig vurdering.

### 9.39 – eksplisitte hundreårsangivelser i eksisterende kalenderkontrakt
Norsk «1700-tallet» behandles som det eksplisitte, inklusive kalenderintervallet 1700–1799. Det er ikke et punktår, en beregnet varighet eller synonymt med et ordinalt århundre uttrykt på en annen måte. Bare en særskilt eksplisitt redaksjonell report-kind, eksakt fire-sifret start med to avsluttende nuller, bindestrek/tankestrek og «tallet», dokumentert scope og ubrutt/kontrollert svaranker er tillatt. Uklar, omtrentlig, sammensatt eller avkortet verdi i metadata avvises. Ordinalårhundrer (inkludert «18. århundre») tolkes ikke automatisk. Samme kalender- og scope-sammenligning, uavhengighetsforbehold, auditreplay og HTTP-kontekst brukes som ved tiår/årsspenn; web markerer nå hundreårsangivelsen som tidsangivelse. Det er ikke lagt til ny motor, canonical ID eller aktivering. Syntetisk regresjon og en privat, ikke-kanonisk diagnose med Beierbrua viser betydningen: Oslo byleksikon omtaler eierskap i 1671 mens SNL plasserer det på 1700-tallet. Kalenderangivelsene overlapper ikke, men de kan omtale separate deler av en eierperiode; ingen logisk motstrid, faktisk eierperiode eller årsak til forskjellen er etablert. Den reelle kildeoppgaven holdes derfor separat til uavhengig historisk vurdering.
