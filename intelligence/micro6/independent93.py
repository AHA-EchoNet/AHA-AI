"""Additional fictional paragraphs. No facts or labels derived from model output."""
import json
from pathlib import Path
import sys
from hybrid90 import samples,encoders
from normalize93 import evaluate

TOPICS = [
    ("Laboratoriet undersøkte lyset og spiringen.","lyset","spiringen",
     "Frøene begynte å spire fordi de ble belyst, fastslår forskerne.",
     "Forskerne fant at spiringen var uavhengig av lyset.",
     "Lyset påvirket temperaturen. Spiringen ble også registrert."),
    ("Loggen omtaler strømmen og avdriften.","strømmen","avdriften",
     "Havstrømmen skjøv fartøyet ut av kurs og forklarer avdriften.",
     "Det var vinden alene som drev fartøyet ut av kurs. Strømmen bidro ikke.",
     "Strømmen ble målt fra land. Mannskapet har flere teorier om avdriften."),
    ("Utredningen gjelder demningen og vannmangelen.","demningen","vannmangelen",
     "Ved å holde tilbake vann skapte demningen vannmangel nedstrøms.",
     "Demningen var fortsatt under planlegging da vannmangelen tok slutt.",
     "Demningen førte til en ny vei. Vannmangelen omtales i et eget kapittel."),
    ("Statistikken viser skatten og utflyttingen.","skatten","utflyttingen",
     "De utflyttede oppga alle den nye skatten som grunnen til at de flyttet.",
     "Analysen utelukker at skatten hadde betydning for utflyttingen.",
     "Skatten økte i samme periode som flere flyttet ut av kommunen."),
    ("To temaer på møtet var tunnelen og reisetiden.","tunnelen","tidsbesparelsen",
     "Tidsbesparelsen kom av at tunnelen erstattet en lang omvei.",
     "Det var den nye rutetabellen som ga hele tidsbesparelsen. Tunnelen endret ikke kjøretiden.",
     "Tunnelen krevde ekstra bevilgninger. Tidsbesparelsen sto også på dagsordenen."),
    ("Arkitekten skriver om takvinduet og lysøkningen.","takvinduet","lysøkningen",
     "Målingene bekrefter at lysøkningen skyldtes takvinduet.",
     "Nye lamper ga lysøkningen. Takvinduet var dekket til hele tiden.",
     "Tegningene viser takvinduet. Måledataene viser en lysøkning uten å forklare den."),
    ("Notatet nevner gjerdet og omveien.","gjerdet","omveien",
     "Fordi gjerdet sperret snarveien, måtte alle gå rundt parken.",
     "Omveien var nødvendig på grunn av veiarbeid og hadde ingenting med gjerdet å gjøre.",
     "Gjerdet ble malt den uken folk begynte å gå omveien."),
    ("Referatet omtaler streikevarselet og bestillingsstoppen.","streikevarselet","bestillingsstoppen",
     "Ledelsen stanset nye bestillinger som følge av streikevarselet.",
     "Streikevarselet kom etter at bestillingsstoppen var opphevet.",
     "Streikevarselet førte til et allmøte. Bestillingsstoppen ble nevnt under eventuelt.")
]


def run(models):
    import numpy as np
    from hybrid90 import topics, scores, measure
    from topics92 import extra
    test = [row for t in TOPICS for row in samples(t,[3])]
    y = np.array([row[2] for row in test])
    base = [r for t in topics() for r in samples(t,range(3))]
    more = [r for t in topics() for r in samples(extra(t),range(3))]
    results = dict(normalized=evaluate(models,{"fresh":test}),raw={})
    for key,train in (("base",base),("expanded",base+more)):
        results["raw"][key] = {m:{"fresh":measure(y,p.argmax(1))}
                               for m,p in scores(train,test,models).items()}
    return results


if __name__=="__main__":
    print(json.dumps(run(encoders(Path(sys.argv[1])))))
