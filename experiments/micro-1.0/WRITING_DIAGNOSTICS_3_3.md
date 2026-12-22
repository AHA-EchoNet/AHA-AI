# Skrivemotor 3.3 – evaluering

Verifisert 3.2-kjøring: 50961899682, seed 42, 160 oppdateringer, 165632 parametere, 27953 måltokens. Tap holdout 6.252624 -> 4.938411; train 6.251577 -> 2.965742. Alle 16 genereringer avsluttet med EOS etter trening, men ingen forventede tekstankere eller eksakte referanser. Modellen er ikke klar for praktisk tekstbearbeiding.

3.3 analyserer de faktiske før/etter-svarene mot en enkel kontroll som kopierer originalen uendret. Måler ordmengde, multiset ord-overlapp, eksakte kopier av treningsreferanser, repetisjon av trigrammer og nye numeriske strenger. Disse signalene er diagnostikk, ikke litterære kvalitetsmål eller faktakontroll. Rapporten grupperer etter kvalitetsdimensjon og bevarer faktiske genereringer. Alle inputhashene må matche frosset pensum.

Kjør etter eksisterende trening:

    python experiments/micro-1.0/writing_diagnostics.py /tmp/aha-writing-micro/report.json --out /tmp/aha-writing-micro/diagnostics.json

Workflow kjører åtte diagnostikktester og publiserer syntetiske modellutdata i loggen. Samme faste treningsprotokoll, ingen endring av modell eller datasett, ingen hyperparameterjustering mot holdout. Ingen autentisk trening, uavhengig slutteksamen eller produksjonsaktivering. Neste: fresh uavhengig evalueringssett og faglig gjennomgang før større modellforsøk.
