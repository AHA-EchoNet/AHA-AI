# AHA Skrivemotor 3.2 – nevralt revisjonsforsøk

Gjenbruker Micro-transformeren og byte-BPE-tokenizeren. Fra tilfeldige vekter, 2 lag, bredde 64, kontekst 512, ordforråd opptil 512 tokens. 160 faste AdamW-oppdateringer, seed 42, batch 4. Kun 32 syntetiske train-rader brukes i tokenizer og optimalisering. 16 holdout-rader brukes til før/etter-måling, aldri checkpoint-valg. Tapet gjelder etterteksten og sluttmarkøren, ikke briefen. Generering er greedy fra prompten uten oppslag i referanser. Rapporten inneholder loss, perplexity, UTF-8, sluttmarkør, tekstankere og eksakt referanselikhet; disse er ikke litterære kvalitetskarakterer.

    python experiments/micro-1.0/writing_micro_training.py --allow-demo --out /tmp/aha-writing-micro

Workflow kjører tre tester, trening og lagrer rapport og kontrollert checkpoint som midlertidig CI-artefakt. Ingen autentisk trening eller produksjonsaktivering. Dette er en isolert modell fra tilfeldige vekter, ikke finjustering av en eksisterende produksjonsmodell. Målingene gjelder ett lite utviklingssett, ikke en uavhengig slutteksamen. De 16 holdout-oppgavene er utviklingsforfattet; ikke bruk dem til hyperparameterjustering og deretter påstå uavhengig generalisering.
