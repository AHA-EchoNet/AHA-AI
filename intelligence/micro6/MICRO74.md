# Micro 7.4 – aktiv og passiv

Bruk miljøet fra MICRO73.md og kjør
`OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:$PYTHONPATH python voice74.py /tmp/frozen`.

Hvert frosset nett får et separat lineært svarlag trent på 256 syntetiske
eksempler med «forårsaket» og «ble forårsaket av». Spørsmålet bruker
«førte … til». Testen gjenbruker hendelsene fra testen i 7.3, som er
utelatt fra treningen. De samme 128 testeksemplene gjentas med «utløste»
og «ble utløst av». Det gir 256 svar per modell og metode. Verbbyttet
er en paret kontroll, ikke et nytt uavhengig utvalg.

I results74.json teller agree like svar og both riktige svar i begge
former av samme påstand. all_eight krever riktig svar for to retninger
i teksten, to i spørsmålet og begge setningsformer. Å svare ja på alt
gir 32/64 på hver form, 32/64 på both og null komplette grupper.

Samlet fikk originalene 396/768 og svarlagene 368/768.
Ingen klarte en komplett gruppe. Behold originalene. Prøv videre med
egne representasjoner av hendelsene i teksten og spørsmålet.
