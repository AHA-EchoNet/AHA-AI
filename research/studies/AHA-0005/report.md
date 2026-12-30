# Resultatrapport AHA-0005 v0.1 – Lik saldo, ulik økonomi

**30. desember 2026 · Civication AI · Eksplorativ syntetisk simulering**

## Forskningsspørsmål

Kan kontantulikhet falle uten at økonomisk utsatthet forsvinner? Vi undersøkte en avgrenset finansregel i Civications eksisterende økonomimotor, ikke faktiske norske husholdninger.

## Resultat

Samme 12 oppdiktede aktører, tre regelvarianter, 30 dager hver. Seks aktører hadde lønnet arbeid én time per ukedag; seks ingen jobbtilgang. Alle hadde samme startbeholdning og regninger. Bare støttetaket ble endret mellom variantene.

| Maksimal støtte per person/dag | Kontant-Gini dag 28 | Kontant-Gini dag 30 | Utbetalt støtte, totalt | Ubetalte regninger, totalt | Ubetalt per person med jobb | Ubetalt per person uten jobb |
|---:|---:|---:|---:|---:|---:|---:|
| 0 kr | 0,474 | 0,375 | 0 kr | 94 800 kr | 6 400 kr | 9 400 kr |
| 20 kr | 0,353 | 0,000 | 4 320 kr | 94 080 kr | 6 280 kr | 9 400 kr |
| 70 kr | 0,355 | 0,000 | 6 120 kr | 92 280 kr | 5 980 kr | 9 400 kr |

I alle tre variantene fikk arbeidsgruppen samlet 21 600 kr utbetalt lønn; 2 160 kr var opptjent, men ennå ikke utbetalt. Alle 12 hadde ubetalte regninger ved dag 30. Uten støtte hadde seks under den konstruerte kontantreserven; med støtte hadde ingen det.

Ved dag 30 satt alle aktørene med 700 kr på konto i begge støttevariantene. Gini ble derfor null, selv om gruppen uten jobb hadde 9 400 kr ubetalt per person og arbeidsgruppen færre restanser. Dette er en mekanisk konsekvens av at regninger bare belastes saldo over reserverammen. Kontant-Gini alene gir et ufullstendig bilde.

Økt tak gir heller ikke nødvendigvis monotont lavere Gini før regningsoppgjøret: 70-kr-varianten gir mer støtte til arbeidsgruppen før første lønnsutbetaling. Støtten er i denne piloten en kontanttilførsel med maksimal sats, ikke en fast daglig utbetaling.

## Metode og etterprøvbarhet

[Protokoll](../../protocols/AHA-0005.md) · [Kildemanifest](sources.json) · [Kjørbar analyse](analyze.mjs) · [Daglige resultater](results.json).

Bruk Node.js: `node analyze.mjs /sti/til/History-Go`, med kildetreet på commit `c4a8978f6d7572e0d33802baea3ffdfddd8249a3` (åpen [PR #7985](https://github.com/Paradispartiet/History-Go/pull/7985)). De 20 importerte kildefilenes Git-blob-SHA-er ble kontrollert. To komplette kjøringer produserte identisk JSON; alle 1 116 kontoavstemminger (12 × 31 × 3, én per konto/dag/variant) var uten feil. Ingen tilfeldig trekning. Beløp i JSON er øre; tabellen viser kroner. Gini er avrundet til tre desimaler.

## Avgrensninger og neste spørsmål

Det er en liten, konstruert modell med fast jobbtilgang, ikke levende arbeidsmarked, realistisk forbruk, statsbudsjett eller fattigdomsmåling. Arbeidet er ikke fagfellevurdert. Den høyere støttesatsen tilfører midler uten en eksplisitt finansieringsmodell. Simuleringen viser en egenskap ved disse reglene, ikke effekten av norsk sosialpolitikk. Undersøk flere månedssykluser, flere arbeidsmuligheter, offentlig budsjett og forbruk før bredere konklusjoner. Ingen produksjonsaktivering, ingen artikkelpublisering.
