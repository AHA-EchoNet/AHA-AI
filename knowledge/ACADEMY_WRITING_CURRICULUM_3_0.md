# Skrivemotor 3.0 – syntetisk skrivepensum

24 nye, utviklingsforfattede norske revisjonsøvelser i åtte kvalitetsdimensjoner. 16 treningskandidater og åtte utviklingsholdout-oppgaver med separate fiktive situasjoner og gruppe-ID-er. Hver rad inneholder arbeidsgrunnlag, førtekst, referanserevisjon, korreksjon, læringsprinsipp og ett konkret tekstanker. Referanserevisjonen er et forslag, ikke eneste riktige løsning. Tekstankeret alene måler ikke litterær kvalitet eller faktatrofasthet.

Ingen rader er godkjent for trening. Holdout er skrevet i samme utviklingsrunde og er ikke uavhengig slutteksamen. Skill denne fra privat Academy-inntak, eksisterende frosne korpus og faktisk modelltrening. Ikke juster modellen mot disse holdout-svarene og kall dem en uavhengig test. Ny ekstern redaksjonell gjennomgang og uavhengige oppgaver gjenstår.

Fra AHA-AI:

    python knowledge/academy_writing_curriculum.py --allow-demo
    cd knowledge && python -m unittest test_academy_writing_curriculum -v

Rapporten inneholder bare tellinger og filhash. Ingen råteksteksport, automatisk treningsgodkjenning eller vektoppdatering.
