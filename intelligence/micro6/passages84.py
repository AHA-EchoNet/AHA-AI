"""Fictional test paragraphs. Columns: cause, effect, support, denial, insufficient."""
CASES = [
    ("tåken", "innstillingen",
     "Flyet var klart til avgang. Ifølge vaktsjefen var det tåken som gjorde at turen ble innstilt.",
     "Mange skyldte på været. Flyselskapet avviste at tåken var årsaken til innstillingen og viste til motorfeil.",
     "Tåken lå over rullebanen da meldingen kom. Ingen oppga hvorfor avgangen var innstilt."),
    ("ombyggingen", "stengingen",
     "Biblioteket holdt stengt hele juni. Det måtte stenge fordi lokalene skulle bygges om.",
     "Ombyggingen var ferdig i mai. Stengingen i juni skyldtes en vannskade og hadde ingenting med byggearbeidet å gjøre.",
     "Biblioteket varslet både ombygging og stenging. Brevet sa ingenting om sammenhengen mellom dem."),
    ("prisøkningen", "kundeflukten",
     "Butikken mistet kunder i april. I undersøkelsen ble prisøkningen identifisert som årsaken til kundeflukten.",
     "Prisøkningen fikk først skylden. Analysen utelukket senere at den hadde ført til kundeflukten.",
     "Kundene ble færre etter at prisene steg. En ny konkurrent åpnet samtidig, og årsaken er uavklart."),
    ("programfeilen", "driftsstansen",
     "Nettstedet var nede i to timer. Loggen viser at programfeilen utløste driftsstansen.",
     "Teknikerne fant en feil i programmet. Den spilte ingen rolle for driftsstansen, som skyldtes kabelbrudd.",
     "Teknikerne fant programfeilen under driftsstansen. De undersøker fortsatt om den hadde betydning."),
    ("vedtaket", "flyttingen",
     "Styret krevde at verkstedet skulle bytte lokaler. Flyttingen var en direkte følge av vedtaket.",
     "Verkstedet hadde allerede flyttet da styret møttes. Vedtaket var ikke årsaken til flyttingen.",
     "Referatet nevner både vedtaket og flyttingen. Det fremgår ikke hvorfor verkstedet byttet lokaler."),
    ("tidevannet", "grunnstøtingen",
     "Båten lå ved brygga. Undersøkelsen slo fast at tidevannet var årsaken til grunnstøtingen.",
     "Det var lavvann den kvelden. Rapporten avviser likevel at tidevannet medvirket til grunnstøtingen.",
     "Båten gikk på grunn ved lavvann. Tidevannet er én av flere mulige forklaringer.")
]


def hand():
    for x,y,*texts in CASES:
        for i,text in enumerate(texts):
            for flip in (0,1):
                neg = " ikke" if flip else ""
                yield f"Lederen sier at rapporten viser at {x}{neg} forårsaket {y}.",text,2 if i==2 else i^flip
