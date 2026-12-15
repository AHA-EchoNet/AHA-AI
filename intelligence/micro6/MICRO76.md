# Micro 7.6 – avgrenset årsaksanalyse

Kjør `python -m unittest` og `python check76.py /sti/til/History-Go`
med History Go på 5cbba94b6ad41370f9cffda53435038a32897f94.
Tre håndplukkede setninger fra Gamle rådhus, Paço Municipal og Barcode
ga støtte i oppgitt retning og ukjent i motsatt retning i alle seks kontroller.
Spørsmålene er konstruert fra utdragene. Dette er en funksjonstest.

route tar utvalgte enkeltsetninger, et spørsmål og en funksjon for øvrige
modellspørsmål. For «Førte X til Y?» returneres status og nullbaserte
setningsnumre. Kun uttrykkelig negasjon gir no. En kjede beskriver en
sti i teksten, uten å bevise direkte årsak. En eksplisitt benektelse
sammen med en slik sti flagges for vurdering. Motstridende ledd brukes
ikke videre. Ukjent grammatikk kan gi feiltolkninger, særlig ved sitater,
forbehold og flere leddsetninger. Bruk kun kontrollerte utdrag.

Modulen er regelbasert og separat fra 7.5. Modellkoblingen er testet med
en stedfortreder. Ingen endringer i produksjon eller trening.
