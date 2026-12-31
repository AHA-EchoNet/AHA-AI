# AHA-0005 v0.4 – Hvem får støtte når den offentlige kassen ikke strekker til?

31. desember 2026 · Isolert mekanismestudie · Ikke fagfellevurdert

## Forskningsspørsmål
Etter v0.3 observerte vi ulike utbetalinger til ellers like aktører. Denne studien isolerer om kontorekkefølgen kan være årsak, og undersøker en alternativ proporsjonal regel under identisk budsjett.

## Forsøksdesign
Vi kjørte den versjonslåste husholdningsmotorens ekte `initializeEconomy`, `observeEconomy`, `reconcileEconomy` og `publicHouseholdFlows` mot et ekte, minimalt kalenderobjekt. Fire konstruerte aktører, én dagsavregning, ingen lønn, kjøp, gjeld, pending-reservasjoner eller supplerende støtte. Beskyttet reserve 700 kr, individuell støttegrense 300 kr. To kravprofiler (300/300/300/300 kr og 300/200/100/0 kr); syv offentlige budsjetter (0 kr, 1 øre, 300, 600, 1 000, 1 200 og 1 500 kr); alle 24 kontorekkefølger per budsjett og profil.

Referanseregelen er motorens eksisterende sekvensielle utbetaling, begrenset av restlikviditet. Kandidaten fordeler `min(budsjett, sum av støttekrav)` proporsjonalt etter hvert krav. Hele øre fordeles med største rest og stabil aktør-ID som siste tie-break. Kandidatens beregnede individuelle tak settes i en ny forsøksinstans før dagsoppgjør; motoren avregner deretter som normalt. Dette er en forskningsadapter, ikke en endring av produksjonsregelen. Metoden isolerer ett oppgjør uten skattemessige eller dynamiske tilbakekoblinger.

## Hovedresultat: fire like krav à 300 kr, budsjett 600 kr

| Mål | Eksisterende regel | Proporsjonal kandidat |
|---|---:|---:|
| Forskjellige utbetalingsvektorer over 24 rekkefølger | 6 | 1 |
| Mulig utbetaling per person | 0–300 kr | 150 kr |
| Maksimal differanse mellom like krav | 300 kr | 0 kr |
| Laveste dekningsgrad | 0 % | 50 % |
| Samlet utbetalt | 600 kr | 600 kr |

Ved 300 kr i kassen fikk én av de fire 300 kr under referanseregelen og de øvrige null; kandidaten ga hver 75 kr. Ved 1 000 kr i kassen var den laveste dekningen 33,3 % med referansen, mot 83,3 % for alle med kandidaten. Når budsjettet dekket alle kravene, var reglene identiske.

For ulike krav på 300, 200 og 100 kr og en fjerde aktør med null krav, ga kandidaten 150, 100, 50 og 0 kr ved budsjett 300 kr. Alle positive krav ble dekket 50 %. Referanseordningen kunne gi minst én aktør med positivt krav null. Dette betyr ikke at proporsjonalitet nødvendigvis er den beste normative prioriteringen; andre mål, som dekning av størst udekket grunnbehov, kan gi andre regler.

I det ekstreme tilfellet med bare ett øre kan alle ikke få samme beløp. Kandidatens stabile ID-regel gjør resultatet rekkefølgeuavhengig, men introduserer en fast prioritet ved helt like rester. En roterende eller akkumulert restprioritet er et mulig videre forsøk.

## Kontroller
14 kombinasjoner × 24 rekkefølger × 2 regler = 672 faktiske dagsoppgjør, 2 688 kontoavstemminger og 672 budsjettavstemminger. Alle bestått. Kandidaten ga identisk utbetalingsvektor på tvers av de 24 rekkefølgene for hver kombinasjon (14/14). Samlet utbetaling var lik den minste av budsjett og samlet krav i alle oppgjør; ingen utbetaling over krav, ingen negativ offentlig kasse. Hele forsøket gjentatt med byteidentisk JSON.

## Reproduksjon og begrensninger
`node analyze.mjs /sti/til/pinned/History-Go > results.json`. [Kildemanifest](../sources.json), kandidatcommit c4a8978f6d7572e0d33802baea3ffdfddd8249a3. De to direkte anvendte filenes blob-hasher ble kontrollert; øvrige filer i manifestet ble ikke brukt i denne isolerte studien. [Data](results.json) inkluderer alle rekkefølger, utbetalinger i øre og sammendrag.

Det er påvist en konkret rekkefølgeeffekt i et kontrollert motoroppgjør. Det er ikke isolert hvor mye av differansen i v0.3 som skyldtes denne mekanismen over 30 dager, og kandidaten er ikke testet i et dynamisk samfunnsforløp. Ingen faktiske norske stønadsregler, normativ konklusjon eller produksjonsaktivering. Neste steg er å teste flerperiodisk fordeling med roterende restprioritet og oppdatert husholdningsøkonomi.
