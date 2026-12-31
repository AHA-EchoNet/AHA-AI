"""Fresh fictional topic set. Third passage in each group lacks causal evidence."""
import json
from pathlib import Path
import sys
import numpy as np
from relevance91 import guard
from hybrid90 import encoders, samples, topics, scores, measure

FRESH = [
    ("En elv skiftet farge.","leirraset","misfargingen",
     "Prøvene viste at leire fra raset ga vannet den brune fargen.",
     "Misfargingen skyldtes alger. Prøvene utelukket leirraset som årsak.",
     "Fargen ble registrert dagen etter leirraset. Vannprøvene er ennå ikke analysert."),
    ("En havn registrerte færre anløp.","avgiften","nedgangen",
     "Rederiene valgte andre havner fordi avgiften ble for høy.",
     "Nedgangen begynte før avgiften ble innført. Havnesjefen avviste at avgiften var årsaken.",
     "Avgiften steg samme år. Ingen spurte rederiene hvorfor de valgte andre havner."),
    ("Arkivet oppdaget skader på gamle kart.","fuktigheten","skadene",
     "Konservatoren knyttet skadene direkte til den høye luftfuktigheten i magasinet.",
     "Kartene var skadet i transporten. Fuktigheten i magasinet hadde ingen betydning.",
     "Luftfuktigheten var høy ved kontrollen. Kartene kan ha vært skadet fra før."),
    ("En fabrikk rapporterte høyere produksjon.","automatiseringen","veksten",
     "Veksten kom av at maskinene nå kunne gå uten manuell betjening.",
     "Fabrikken presiserte at veksten skyldtes lengre skift og ikke automatiseringen.",
     "Automatiseringen og veksten er omtalt i hver sin del av årsrapporten."),
    ("Det oppstod sprekker i tunnelen.","sprengningen","sprekkene",
     "Ingeniørene konkluderte med at sprengningen hadde skapt sprekkene.",
     "Bildene viser de samme sprekkene før sprengningen. De ble ikke skapt av den.",
     "Inspeksjonen etter sprengningen avdekket sprekkene. Det mangler bilder fra før arbeidet."),
    ("Et verksted slet med å levere i tide.","streiken","leveringsproblemene",
     "Leveringsproblemene var en direkte konsekvens av streiken hos leverandøren.",
     "Streiken berørte et annet varehus og var uten sammenheng med leveringsproblemene.",
     "Både streiken og en feilbestilling kan forklare problemene. Saken er ikke avklart."),
    ("Et fjellvann fikk lavere vannstand.","tappingen","vannstandsfallet",
     "Vannstandsfallet skyldtes tappingen gjennom den nye luka.",
     "Luka var stengt hele uken. Tappingen kan derfor utelukkes som årsak til vannstandsfallet.",
     "Tidspunktet for tappingen er ukjent. Målerne registrerte et fall i vannstanden i juli."),
    ("En radiosending ble avbrutt.","sikringsbruddet","avbruddet",
     "Da sikringen røk, mistet senderen strømmen. Det var derfor sendingen stoppet.",
     "Sikringsbruddet rammet bare lyset i gangen. Avbruddet skyldtes en feil på antennen.",
     "Sikringsbruddet og avbruddet ble meldt omtrent samtidig. Feilsøkingen fortsetter.")
]


def challenges():
    regular,swapped,incidental = [],[],[]
    keys = []
    for i,topic in enumerate(FRESH):
        group = list(samples(topic,[3]))
        regular.extend(group)
        keys.extend([topic[1:3]]*len(group))
        other = samples(FRESH[(i+1)%len(FRESH)],[3])
        swapped.extend((a,s,2) for (a,_,_),(_,s,_) in zip(group,other,strict=True))
        text = f"{topic[0]} Referatet nevner {topic[1]} i vedlegget."
        incidental.extend((a,text,2) for a,_,_ in group[:2])
    return regular,swapped,incidental,keys+keys+[t[1:3] for t in FRESH for _ in range(2)]


def run(models):
    train = [r for t in topics() for r in samples(t,range(3))]
    test,swapped,incidental,keys = challenges()
    data = test+swapped+incidental
    y = np.array([r[2] for r in test])
    size = len(test)
    def report(pred):
        return dict(**measure(y,pred[:size]),
                    unrelated=int((pred[size:2*size]==2).sum()),
                    incidental=int((pred[2*size:]==2).sum()))
    result = {}
    for k,v in scores(train,data,models).items():
        pred = v.argmax(1)
        checked = np.array([guard(p,row[1],*terms)
                            for p,row,terms in zip(pred,data,keys,strict=True)])
        result[k] = dict(**report(pred),guarded=report(checked))
    return result


if __name__=="__main__":
    print(json.dumps(run(encoders(Path(sys.argv[1])))))
