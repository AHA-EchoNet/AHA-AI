# AHA AI

AHA AI er et utviklingsprosjekt for en egen norsk språkmodell og en kunnskapsmotor som kan vise hvilke kilder et svar bygger på.

- **AHA Knowledge Engine** skal koble sammen språklistene, Skrivekunstakademiet, Fagverket, PlaceCard og quizene. Hver oppføring skal beholde kilde, versjon og bruksrettigheter ved import.
- **AHA Micro** er modellsporet: små, eksperimentelle språkmodeller som trenes fra tilfeldige startvekter, uten å bygge videre på en eksisterende språkmodell.

## To forskjellige tester

**Uten kilder:** Mål hva modellen har lært. Hold hver testet kunnskapsgruppe utenfor både treningsdataene og oppslagsregisteret. Dersom samme faktum finnes i et stedskort og en quiz, må de ligge i samme gruppe før datasettet deles.

**Med kilder:** Mål hvor godt systemet finner og bruker kilder. Test med nye spørsmålsformuleringer, og kontroller at svaret viser til riktig kilde. Et godt oppslag er ikke i seg selv bevis på hva modellen har lært.

## Status

Dette er oppstarten av repositoriet. Tidligere lokale prototyper, modellvekter og læreinnhold er ikke lagt inn i denne commiten. Første mål er en liten, sporbar prøveimport med en test som fanger opp samme faktum på tvers av kilder. Import til trening og viderepublisering vurderes hver for seg.
