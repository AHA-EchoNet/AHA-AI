# Skrivemotor 3.6 – syntetisk språklig grunntrening

3.5 stoppet ved manglende NumPy. Vektfingeravtrykket bruker nå rå uint8-tensorbytes, med dtype og form, uten NumPy. Regresjonstest simulerer manglende NumPy. Den tidligere smoke-kjøringen hadde samme feil i den nye testen.

3.6 gjenbruker dialectical_language_corpus og freeze_corpus, med eksisterende syntetiske familier demo, practice, grammar, evidence, passage. Maks 48 train-rader per familie, aldri validering/test. Felles tokenizer læres fra de valgte train-radene og 64 skriveøvelser. To armer med identiske startvekter: 80 oppvarmingssteg på kun revisjonsreferanser vs bred syntetisk språkdata, deretter 160 revisjonssteg på de samme 64 øvelsene. Optimizer resettes ved spesialisering. Antall måltokens rapporteres; det er ikke likt budsjett i tokens. Kontrollert finalsteg, ikke modellvalg. Faktisk generering på de åtte nye utviklingsoppgavene og 16 tidligere undersøkte.

    python experiments/micro-1.0/writing_language_warmup.py --allow-demo --out /tmp/writing-language

Ingen private tekster, eksterne korpus eller API-kall. Eksisterende autentiske språk- og History Go-adaptere krever individuelle godkjenninger; ingen slik godkjent eksport er bekreftet i denne fasen. Dette er et lite syntetisk forsøk, ikke generell norsk pretraining. Fire tester, to checkpoint-filer i CI-artefakt, ingen produksjonsaktivering.
