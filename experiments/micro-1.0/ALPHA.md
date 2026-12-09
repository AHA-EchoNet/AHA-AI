# AHA AI 3.0 Alpha

Teknisk testversjon, ikke produksjon. Baseline 2.9 bestod alle fem workflow-kjøringer;
release-gate på run 48146043766 verifiserte 10 syntetiske kildeutdrag,
136 960 modellparametere, fire numeriske paritetstilfeller og seks
nettleser/skjermkombinasjoner. SHA-256 for baseline-nettsted:
2ef551e0ca518f7bdc1e05f9dc90d782e9d7e36e5ff3fee9e6fe4541af2247d4.
Dette gjelder 2.9-bygget, ikke det nye 3.0-bygget.

## To pakker

1. AHA-3.0-Alpha-kildedemo.html: enkeltfil med søk, avgrenset
   kildebasert svar og fast syntetisk læringssti. Ingen språkmodell.
   Pakk ut artefakt aha-alpha-offline-source og åpne HTML-filen i en
   nettleser som tillater lokale HTML-filer. Ny automatisk file://-test
   i Chromium og WebKit, nettverk av, tre skjermstørrelser.
2. aha-synthetic-model-demo: komplett testnettsted med lokal
   Micro-generering i Web Worker. Pakk ut og kjør:
   
       python -m http.server 8765 --bind 127.0.0.1 --directory /PATH/TO/UNZIPPED

   Åpne http://127.0.0.1:8765 på samme maskin. Dette gir ikke en
   testadresse på en annen enhet; Pages er fortsatt deaktivert.

Kildepakken kan også bygges uten PyTorch:

    python experiments/micro-1.0/build_static_demo.py --out /tmp/aha-alpha-source --single-file /tmp/AHA-3.0-Alpha-kildedemo.html

## Fysisk iPad-akseptanse (ikke gjennomført)

- Åpne kildedemoen i en faktisk nettleser, ikke bare en statisk forhåndsvisning.
- Test stående/liggende skjerm, trykk på eksempler, kildesøk, læringssti og kilder.
- Kontroller at teksten ikke overlapper og at det ikke er horisontal rulling.
- For modellpakken: bruk et godkjent statisk testnettsted; test generering,
  respons, feilmelding og at ingen tekst sendes eksternt.
- Registrer iPad-modell, iPadOS, nettleser, resultat og dato.

## Status

Alfabygg må bestå ny release-gate før det betegnes som verifisert.
Automatiske tester gir ikke dokumentasjon på generell språkforståelse.
Større separat grammatikkmodell: 26/84 valideringsoppgaver, syntetisk
praksismodell 0/32 testoppgaver. Ingen reelle produksjonstekster, kilder
eller fagrelasjoner godkjent eller importert. Ingen publisering, merge
eller endring av Pages-innstillinger utført.
