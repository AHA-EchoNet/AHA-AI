# Micro 8.3 – positive og negative påstander

Bruk miljøet fra MICRO73.md.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:$PYTHONPATH python contrast83.py /tmp/frozen

De 576 treningsoppgavene fra 8.2 beholdes. Seks nye emnepar og tolv
nye utdragsmaler gir 144 syntetiske oppgaver per modell. Påstandsmalen
er uendret. Noen kombinasjoner gir kunstig språk. Dette er en intern
test med gjentatte maler og ingen ekstern validering.

Previous trener den justerte 8.2-varianten på nytt. Interaction trener to
separate projeksjoner med 16 verdier hver og en vektor for usikkerhet.
De 4112 parameterne ligger i svarlaget. Grunnmodellen er frosset i
begge nye varianter. Påstand og utdrag sammenlignes med skalarprodukt.
Paired legger i tillegg inn et tap som trekker representasjonene av
motsatte påstander mot motsatt fortegn. Én påstand er nok ved bruk.

Tre modeller på samme test gir 432 vurderinger. I rekkefølgen ovenfor
ble 174, 201 og 198 riktige. Av 144 avgjørbare par ble begge påstander
riktig klassifisert i 12, 39 og 36 tilfeller. Endringen i hele svarlaget
ga høyere treff på denne testen. Ekstra partap ga ingen gevinst.
Matrisene følger rekkefølgen støtte, motsigelse, utilstrekkelig belegg
med fasit per rad. Ingen modellfiler er overskrevet.
