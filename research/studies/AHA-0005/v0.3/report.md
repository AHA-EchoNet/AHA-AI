# AHA-0005 v0.3 – Inntekt, forbruk og offentlig likviditet

31. desember 2026 · Avgrenset syntetisk metodepilot · Ikke fagfellevurdert

## Problemstilling og design
Hvordan påvirker en skattefinansiert og likviditetsbegrenset støtteordning modellert husholdningsforbruk, kontantulikhet og betalingsrestanser?

Fire identiske syntetiske aktører, to jobber, alle kvalifiseres gjennom motorens kurs og prøve. Én måned (30 dager) per scenario; redusert fra den planlagte 90-dagers horisonten for å isolere regnskaps- og behovsmekanismer. Hver aktør starter med 1 500 kr, beskyttet reserve 700 kr, månedlige regninger 9 400 kr. Lønn 180 kr/t, opptil åtte timer per ukedag i fire totimersblokker. Skatt 20 % på ukentlig lønnsutbetaling; modellparametere, ikke norske satser. Betalte modellmåltider koster 60 kr per hendelse, gratis hvile er en forenklet aktivitet. Begge gir 100 poeng modellert behovslindring. Disse er tekniske testparametere og ikke fysiologisk, ernæringsmessig eller kostnadsmessig kalibrert.

Tre varianter: ingen støtte med 6 000 kr offentlig åpningsbeholdning; 300 kr/dag maksimalt behovsprøvd støtte med 6 000 kr åpningsbeholdning; samme støtteregel med 0 kr åpningsbeholdning. Støtte begrenses til tilgjengelig offentlig likviditet, ikke automatisk lånefinansiering. Lønn kommer fra ekstern, ufinansiert jobbmodell; ingen komplett privat bedriftsøkonomi eller offentlige tjenesteutgifter i denne piloten.

## Resultater dag 30

| Støttetak | Offentlig startkasse | Utbetalt støtte | Måltidshendelser | Betalingsrestanser | Kontant-Gini | Offentlig sluttkasse |
|---:|---:|---:|---:|---:|---:|---:|
| 0 kr | 6 000 kr | 0 kr | 414 | 18 800 kr | 0,500 | 16 944 kr |
| 300 kr | 6 000 kr | 15 864 kr | 666 | 18 800 kr | 0,404 | 1 080 kr |
| 300 kr | 0 kr | 9 864 kr | 568 | 18 800 kr | 0,409 | 1 080 kr |

Samme brutto utbetalt lønn, 54 720 kr, og skatt, 10 944 kr, i alle tre. Hver av de to ansatte fullførte 168 arbeidstimer; noe opptjent lønn var ikke utbetalt ved dag 30. Offentlig kasse ble aldri negativ. Med støtte og startkasse 6 000 kr var kassen null ved ni dagsavslutninger; med null startkasse var den null ved 16 dagsavslutninger (dag 1–30, ikke dag 0). De to personene uten jobb hadde 9 400 kr restanse hver i alle scenarioene, mens de ansatte ikke hadde restanser. Støtte gikk i hovedsak til forbruk og likviditet; den fjernet ikke den konstruerte restansen.

## Fordelingsskjevhet ved knapp likviditet

I 6 000-kr-varianten mottok de to ellers like ikke-ansatte henholdsvis 6 820 og 6 564 kr (256 kr forskjell). I nullstartvarianten var beløpene 5 100 og 4 764 kr (336 kr forskjell). Koden itererer kontoer og beregner støtte som minimum av individuelt behov og løpende tilgjengelig offentlig likviditet. Observasjonen er derfor forenlig med rekkefølgefølsomhet når kassen tømmes; årsaken er ikke isolert gjennom permutasjon av aktørrekkefølgen ennå.

Behovsscoren for sult var maksimalt 100 uten støtte og 52 i støttevariantene ved dag 30. Det er en intern spillverdi, ikke en klinisk måling. Måltidsantall er modellhendelser i den generiske valgalgoritmen, ikke faktisk mat- eller energiinntak; algoritmen tillater også mange aktiviteter per døgn. Ingen kostholdsråd eller vurdering av realistiske matbudsjetter.

## Etterprøvbarhet
Samme [kildemanifest](../sources.json), 20 Git-blob-hasher verifisert på nytt, History-Go kandidatcommit c4a8978f6d7572e0d33802baea3ffdfddd8249a3, [PR #7985](https://github.com/Paradispartiet/History-Go/pull/7985). Kjør `node analyze.mjs /sti/til/pinned/History-Go > results.json`. To kjøringer ga identisk JSON. 93 dagsobservasjoner, 372 konto-snapshot-avstemminger uten feil samt 93 offentlige kasseavstemminger, sammenholdt med husholdningenes transaksjoner. [Daglige resultater](results.json) er i øre, med kolonnedefinisjoner og individuelle kontrollpunkter.

## Videre
90-dagers replikasjon med flere aktører, realistisk måltids- og hvilerytme, finansierte arbeidsgivere og kommunale tjenester; test av aktørrekkefølge og proporsjonal fordeling under knapphet. Ingen endring i produksjonsappen, ingen redaksjonell godkjenning eller påstand om norsk samfunnsstatistikk.
