# Skrivemotor 3.1 – litterær fordypning

24 nye syntetiske revisjonsøvelser: undertekst, kontraster, konkrete detaljer, perspektiv, sjanger, narrativ progresjon, setningsrytme, kildeavgrensning og minst mulig inngrep i godkjent forfattertekst. Samlet 48 øvelser: 32 kandidater til trening, 16 reserverte utviklingsoppgaver. De opprinnelige 24 radene er bevart; den nye validatoren binder den opprinnelige Git-bloben og avviser identiske tekstfelter, identifikatorer og gruppe-ID-er på tvers av versjonene.

Kjør fra AHA-AI:

    python knowledge/academy_writing_expansion.py --allow-demo
    cd knowledge && python -m unittest test_academy_writing_expansion -v

Ingen godkjenning, modelltrening, vekter eller private tekster. Eksakt dublettkontroll er ikke semantisk uavhengighet: begge sett er utviklingsforfattet, og oppgavetyper er bevisst beslektet. Uavhengig litterær vurdering og helt nye slutteksamensoppgaver kreves før påstander om generalisering. Referanseteksten er én mulig løsning. Neste steg: et eksplisitt syntetisk modellforsøk med separat tillatelse, kun treningsdelen i læringen, og rapportering av baseline og begrensninger.
