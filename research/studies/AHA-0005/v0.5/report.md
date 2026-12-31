# AHA-0005 v0.5 – Fordeling over tre måneder

31. desember 2026 · Eksplorativ syntetisk delmodell · Ikke fagfellevurdert

## Spørsmål
Hvor mye vedvarer rekkefølgeeffekten fra v0.4 når lønn, skatt, forbruk, behovsprøvd støtte og regninger gjentas over 90 dager?

## Design
Fire fiktive personer, to med faste arbeidsmuligheter og to uten. Samme startsaldo 1 500 kr, kontantreserve 700 kr, støttetak 300 kr/dag, månedlige regninger 9 400 kr. Arbeidsgruppen har 8 timers arbeid per ukedag à 180 kr/t, 20 % skatt på ukentlig lønn. Hver person forsøker et generisk daglig kjøp inntil 300 kr, i trinn på 60 kr innenfor saldo. Dette er et syntetisk forbruksmål, ikke matbudsjett eller ernæringsmodell. Lønn og kjøp er eksterne strømmer, ikke finansiert bedriftsproduksjon. Offentlig kasse har startbeholdning 0 eller 6 000 kr og tilføres ukentlig lønnsskatt, uten andre offentlige utgifter.

Åtte 90-dagers forløp: to startkasser, to regler og to kontorekkefølger (bytter plass på de to identiske aktørene uten jobb). Referanse er ekte sekvensielt dagsoppgjør. Kandidaten beregner proporsjonale individuelle støttetak etter forventet ukepayroll, med største rest i øre og roterende ID-prioritet ved lik rest. Den faktiske husholdningsmotoren avregner begge; kandidatens tak settes midlertidig og gjenopprettes etter oppgjør. Lønnsavregning kontrolleres eksplisitt mot prognosen. Ingen endring i originalmotoren.

## Resultater ved dag 90
| Startkasse | Regel | Støtte til C | Støtte til D | Differanse | Samlet støtte |
|---:|---|---:|---:|---:|---:|
| 0 kr | Sekvensiell, C før D | 18 000 kr | 16 560 kr | 1 440 kr | 34 560 kr |
| 0 kr | Proporsjonal | 17 280 kr | 17 280 kr | 0 kr | 34 560 kr |
| 6 000 kr | Sekvensiell, C før D | 19 900 kr | 18 660 kr | 1 240 kr | 40 560 kr |
| 6 000 kr | Proporsjonal | 19 280 kr | 19 280 kr | 0 kr | 40 560 kr |

Ved ombytting av kontorekkefølgen reverseres de sekvensielle C/D-utbetalingene eksakt. Kandidaten produserte identiske dagsaggregater, personkontrollpunkter og krav-/utbetalingshistorikk under begge rekkefølger for begge startkasser. Med likt positivt krav var C/D-utbetalingene ulike på henholdsvis 12 og 11 dager under sekvensiell regel, og null dager under kandidaten.

Samlet skatteinntekt var 34 560 kr av 172 800 kr utbetalt bruttolønn i alle forløp; ingen negativ offentlig kasse. Kassen var null ved 42 dagsavslutninger uten startkasse, 32 med startkasse. Begge regler brukte samme totale støtte og hadde samme samlede betalingsrestanser (56 400 kr). Arbeidsgruppen hadde null restanser, ikke-arbeidsgruppen 28 200 kr hver. Samlet udekket konstruert kjøpsmål var 17 640 kr uten startkasse og 12 480 kr med startkasse; også likt for begge regler. Kjøpsgapet mellom de to ikke-ansatte var 1 440 respektive 1 200 kr under sekvensiell regel, og null under proporsjonal regel. Kontant-Gini var omtrent 0,50 ved slutten uavhengig av regel.

Rettferdigere fordeling innenfor en likebehovsgruppe løser derfor ikke finansieringsknapphet eller arbeidsinntektsforskjellene i denne modellen. Det er ikke en normativ friskmelding av proporsjonalitet.

## Etterprøvbarhet
Åtte forløp × 91 snapshots (inkludert start) = 728 avstemminger av offentlig kasse og 2 912 konto-snapshot-avstemminger. 720 dagsoppgjør. Alle kontroller bestått; to komplette kjøringer produserte identisk JSON. [Kildemanifest](../sources.json) fra kandidatcommit c4a8978f6d7572e0d33802baea3ffdfddd8249a3; to direkte innleste Git-blob-hasher verifisert. Kjør `node analyze.mjs /sti/til/pinned/History-Go > results.json`. [Data](results.json) har daglige aggregater, personkontrollpunkter og krav-/utbetalingshistorikk; beløp i øre.

## Avgrensning
Kalender- og husholdningsmotor er faktisk kjørt; studie, autonom behovsstyring, finansierte arbeidsgivere og offentlig tjenesteproduksjon er ikke del av forsøket. Arbeidstid og utgifter er konstruerte, ikke norsk statistikk. Kun to rekkefølger i langtidsforsøket, ikke alle 24; v0.4 dekket alle for ett oppgjør. Roterende øre-prioritet er med i algoritmen, men dette forsøket isolerer ikke dens virkning ved oddetallsrester eller alle delmengder av aktører. Ingen produksjonsaktivering. Neste fase: heterogene arbeidstimer, dynamisk finansiert arbeidsmarked, offentlig tjenestebudsjett og uavhengig validering.
