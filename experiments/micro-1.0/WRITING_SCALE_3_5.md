# Skrivemotor 3.5 – kontrollert dataskalering

To parvise forsøk (seed 42 og 73), hver med 32 kontra 64 syntetiske eksempler. Samme Micro-arkitektur, tokenizer fra den felles 32-delen, identiske startvekter per seed, AdamW 0.001, batch 4, 160 oppdateringer. Samme antall samplede rader, men ikke nødvendigvis samme antall måltokens; rapporteres separat. Ingen holdout inngår i tokenizer eller optimalisering. Åtte nye utviklingsoppgaver evalueres etter siste steg, 16 tidligere undersøkte oppgaver rapporteres separat. Ingen modellvalg eller hyperparameterjustering. Kopikontroll inkludert.

    python experiments/micro-1.0/writing_scale_training.py --allow-demo --seed 42 --out /tmp/writing-scale-42

GitHub-kjøringen lagrer begge modellfiler og full rapport per seed, og kontrollerer gjeninnlasting. Tre nye tester. Dette er ikke uavhengig eller statistisk tilstrekkelig dokumentasjon av generell kvalitet. Felles tokenizer isolerer datavariasjon bedre, men ulike eksempellengder og innhold påvirker treningsmengden; ingen kausal konklusjon utover denne avgrensede sammenligningen. Ingen autentisk trening eller produksjonsaktivering.
