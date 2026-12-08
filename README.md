# AHA AI

AHA AI er et utviklingsprosjekt for en egen norsk språkmodell og en kunnskapsmotor som kan vise hvilke kilder et svar bygger på.

- **AHA Knowledge Engine** skal koble sammen språklistene, Skrivekunstakademiet, Fagverket, PlaceCard og quizene. Hver oppføring skal beholde kilde, versjon og bruksrettigheter ved import.
- **AHA Micro** er modellsporet: små, eksperimentelle språkmodeller som trenes fra tilfeldige startvekter, uten å bygge videre på en eksisterende språkmodell.

## To forskjellige tester

**Uten kilder:** Mål hva modellen har lært. Hold hver testet kunnskapsgruppe utenfor både treningsdataene og oppslagsregisteret. Dersom samme faktum finnes i et stedskort og en quiz, må de ligge i samme gruppe før datasettet deles.

**Med kilder:** Mål hvor godt systemet finner og bruker kilder. Test med nye spørsmålsformuleringer, og kontroller at svaret viser til riktig kilde. Et godt oppslag er ikke i seg selv bevis på hva modellen har lært.

## Status

Prototypene er lagt inn som kildekode. Modellvekter og virkelig læreinnhold er ikke inkludert. Første mål er en liten, sporbar prøveimport. Import til trening og viderepublisering vurderes hver for seg.

- [Kunnskapsmotor 0.3](knowledge/README.md): fem formater, syntetiske eksempler og kontroll av samme faktum på tvers av kilder.
- [AHA Micro 0.1](experiments/micro-0.1/README.md) og [0.2](experiments/micro-0.2/README.md): opprinnelige treningseksperimenter.
