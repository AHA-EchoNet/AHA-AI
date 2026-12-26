# Academy 15.9 – treningsgrunnlag

Fra 177 kuraterte fagverk på eksisterende History-Go-treningssteder legges det til 1 218 setninger med 15 764 ord fra guiding_questions og observable_traces (observation, interpretation_boundary). Tekstene dedupliseres på ordsekvens mot tidligere treningsmateriale. Kildebaner, blob-hasher og antall finnes i academy-159.json. Eksisterende kildehenvisninger i 15.5 og tidligere versjoner gjelder fremdeles.

Etter normalisering og dokumentdeduplisering gir korpuset 5 232 enheter med 1 681 786 tegn. Evalueringen bruker det tidligere strenge kontrollsettet fra 14.9 og fjerner ytterligere dokumenter som deler fem sammenhengende ord med utvidet treningsmateriale. 294 dokumenter med 71 166 tegn gjenstår. Dette hindrer den målte direkte overlappingen, ikke alle mulige semantiske likheter. Råtekstene eksporteres kun til privat arbeidsfil for trening og kommer ikke med i publiseringspakken.

Kjør fra experiments/insight-bridge med HISTORY_GO_ROOT og AHA_ROOT satt til de låste kopiene:
```sh
node academy-corpus-159.cjs
AUDIT_159=1 node --test academy-lm-159.test.cjs
```
