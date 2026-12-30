# Når menyen endrer seg, endres ikke nødvendigvis prisen

**AHA Research · AHA-0001 · Fysen · v0.1 · 30. desember 2026**

Første delstudie av nordiske restaurantpriser. Kildene er daterte, manuelt gjennomgåtte observasjoner fra Fysens ikke-aktiverte kandidatarkiv, ikke ferske eller produksjonsgodkjente menyer. Dette er en metodepilot og ikke en prisindeks.

## Stockholm: Sturehof

Fire daterte à la carte-observasjoner samme uke gir 213 menyrader fordelt på 68 identiteter. 39 identiteter har samme registrerte beløp i alle fire bilder. En enhet er en unik kombinasjon av seksjon, navn, porsjon og merknad.

| Dato | Før / etter | Matchet | Uendret | Økt | Lavere | Ikke gjenfunnet | Tilkommet |
|---|---:|---:|---:|---:|---:|---:|---:|
| 07.–10. des. | 51 / 52 | 46 | 46 | 0 | 0 | 5 | 6 |
| 10.–12. des. | 52 / 56 | 47 | 46 | 0 | 1 | 5 | 9 |
| 12.–13. des. | 56 / 54 | 51 | 51 | 0 | 0 | 5 | 3 |
| Sum intervaller | – | 144 | 143 | 0 | 1 | 15 | 18 |

99,3 % av de matchede rad-intervallene har uendret registrert pris. Dette er ikke 144 uavhengige retter; samme rett kan inngå i flere intervaller. Median nominell prosentvis endring er 0 % i alle tre intervaller. Mellom første og siste dato er alle 40 matchede rader uendret. Én midlertidig registrert prisnedgang i de tilstøtende bildene skal ikke omtolkes til en generell prisnedgang.

33 inn-/utgående rad-hendelser viser at sammensetningen også endres. At en rett ikke gjenfinnes i bildet beviser ikke at den er tatt permanent av menyen.

## Reykjavík og Stockholm: sammenlignbarhet

| Restaurant | Referanserader | Samme registrerte ordinære beløp | Ikke sikkert sammenlignbare |
|---|---:|---:|---:|
| Old Iceland (1.–15. des.) | 16 | 13 | 3 endrede rettidentiteter |
| Borgmästar’n (1.–13. des.) | 24 | 20 | 2 uavklarte prisenheter + 2 forsvunne prisalternativer |

Old Iceland har i tillegg én prisstrid blant de tre erstatningene; den er ikke regnet som prisendring av samme rett. Borgmästar’ns to språkversjoner har samsvarende beløp for 22 observerte rader, men to av disse har uavklarte historiske prisenheter og holdes derfor utenfor ordinær sammenligning. Samsvar mellom språkversjoner er ikke en ekstra tidsobservasjon. Undersøkelsene bruker dokumenterte, manuelt vurderte koblinger; ingen ny uavhengig kontroll av restaurantens originalkilder er utført.

## Konklusjon

En enkel sammenligning av gjennomsnittsprisen på hele menykortet kan blande prisendringer med menyendringer. I dette avgrensede utvalget er endringer i utvalg vanligere enn registrerte endringer i beløp for sammenlignbare rader. Dette sier ikke at restaurantprisene i Norden er stabile, eller at faktiske porsjoner og ingredienser er uendret.

Videre arbeid: et fast matchet panel med flere restauranter per by, dokumentert menytype, valuta, dato og prisvilkår over måneder eller år; separat rapportering av inn-/utgående vareutvalg. Prisindeks krever et definert utvalg og vekting.

## Reproduksjon

[Kildemanifest](sources.json) · [Analyseprogram](analyze.mjs) · [Aggregerte resultater](results.json).

Analyseprogrammet kontrollerer alle åtte kildeblobber ved angitt commit, unikhet og eksakt sammenligningsnøkkel. Kjør med Node 24 fra en kildekopi med `node analyze.mjs /sti/til/fysen`. Ingen individuelle menypriser eller rå tilbud kopieres til forskningsportalen. Fysens åpne PR #1554 og alle produksjonsporter forblir urørt. Resultatene er ikke fagfellevurdert.
