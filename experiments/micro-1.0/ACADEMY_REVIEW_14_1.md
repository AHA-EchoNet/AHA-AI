# Academy 14.1 – ny vurdering av en lagret sak

Bruk en privat lokal testfil og syntetiske eksempler som i
[14.0](ACADEMY_MEMORY_14_0.md). Kjør fra denne mappen med Python og Node.

    python academy_review_141.py "$fil"

Kommandoen henter aktiv sak gjennom 14.0 og leser utsagnene på nytt.
Den gir bare sted, hendelseskoder og utsagnstyper til den lokale
sammenligningen i dialectical-assessment.cjs. Numrene i earlier, later
og excluded teller fra én i opprinnelig rekkefølge. Ved endring under
beregningen avvises resultatet. Bruk revision ved neste lagring.

Hver sak antas å omhandle én bestemt stenging. En hypotese prøves
betinget og merkes tentative. En mulig konflikt forutsetter samme
stenging og samme årsak. Ulike årsaker kan virke sammen. Lik retning
gir ingen garanti for uavhengige kilder. Ingen vurderinger skrives
tilbake, og en person må undersøke kildene. Dette er regelbasert lokal
sammenligning, uten ekstern kvalitetsport, språkmodell eller nettchat.

    python -B -m unittest test_academy_review_141 test_academy_memory_140 test_academy_dialogue
    node --test ../insight-bridge/academy-memory.test.cjs
