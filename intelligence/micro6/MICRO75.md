# Micro 7.5 – retning i korte setninger

Kjør `python relation75.py` med NumPy. Modulen er et separat forsøk uten
vektene fra Micro. Den får hjelp av en håndskrevet analyse som henter
to enkeltord fra spørsmålet og sammenligner rekkefølgen i påstanden.
Ridge-regresjon lærer hvordan ordene mellom hendelsene påvirker retningen.
Bare eksakte mellomfraser fra treningen godtas. Ukjente fraser gir avståelse.

Samme hendelsesdeling som i 7.4. Første forsøk har 256 treningseksempler.
Det andre har 512 og inkluderer «utløste» og «ble utløst av» med andre
hendelser enn i testen. Dermed måler transfer i andre forsøk kun nye
hendelser. Begge forsøk avstår på «skapte» og «skyldtes».
Complete teller grupper med åtte korrekte svar. Avståelser teller aldri
som riktige. Resultatene måler avgrenset mønstergjenkjenning og sier
lite om forståelse av fri tekst. Ingen endring i produksjonsmodellen.
