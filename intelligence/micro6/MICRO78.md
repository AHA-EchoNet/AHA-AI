# Micro 7.8 – ja, nei og ukjent

Bruk miljøet fra MICRO73.md.

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=..:$PYTHONPATH python tri78.py /tmp/frozen

Tre frosne modeller får hvert sitt lineære svarlag med ridge-regresjon
på 192 syntetiske oppgaver. Testen har 48 oppgaver med nye hendelsesord
og verbet «skapte», som er kjent for reglene og utelatt fra treningen
av svarlaget. Ukjent betyr her bare omvendt retning uten eksplisitt belegg.
Matrisene viser fasit per rad og svar per kolonne i rekkefølgen labels.

Det opprinnelige tvangsvalget kan ikke svare ukjent. Det får 46 treff
på tre gjentakelser av samme test. Svarlagene får 47. Kildekontrollen
erstatter ubegrunnede svar med ukjent og øker treffene til 81, men bare
33 av 96 avgjørbare spørsmål får ja eller nei. Regler alene treffer
48 av 48 på den snevre grammatikken. Dette viser ingen gevinst av å
legge til svarlaget. Ingen produksjonsendringer eller lagrede modellvekter.
