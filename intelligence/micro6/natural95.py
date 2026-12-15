"""Manually labelled, fictional contrast pairs. No external factual claims."""
import json
from causes94 import answer

ROWS = [
    ("Den nye broen spilte en rolle for veksten i handelen. Også havna ble utvidet.",
     "den nye broen","veksten i handelen","yes","unknown"),
    ("Både veiarbeidet og snøfallet bidro til forsinkelsen. Bussen kom en time for sent.",
     "veiarbeidet","forsinkelsen","yes","no"),
    ("Økt kapasitet var én av flere faktorer bak nedgangen i ventetiden.",
     "økt kapasitet","nedgangen i ventetiden","yes","no"),
    ("Lavtrykket var den eneste årsaken til endringen i vannstanden.",
     "lavtrykket","endringen i vannstanden","yes","yes"),
    ("Den kalde våren forklarer bare en del av avlingstapet.",
     "den kalde våren","avlingstapet","yes","no"),
    ("Prisfallet skyldtes lavere avgifter. Det kan ha vært flere grunner.",
     "lavere avgifter","prisfallet","yes","unknown"),
    ("Det er usikkert om de nye rutene bidro til økningen i trafikken.",
     "de nye rutene","økningen i trafikken","unknown","unknown"),
    ("Kostnadsøkningen kom etter flyttingen. Styret fastslo aldri hvorfor utgiftene økte.",
     "flyttingen","kostnadsøkningen","unknown","unknown"),
    ("Ingen har påvist at de nye pumpene bidro til trykkfallet.",
     "de nye pumpene","trykkfallet","unknown","unknown"),
    ("Sterk vind bidro ikke til strømbruddet. En kabel ble skadet under graving.",
     "sterk vind","strømbruddet","no","no"),
    ("Forsinkelsen skyldtes ikke tåken, men et manglende mannskap.",
     "tåken","forsinkelsen","no","no"),
    ("Overopphetingen hadde ingen betydning for driftsstansen.",
     "overopphetingen","driftsstansen","no","no"),
    ("Frost bidro til lekkasjen. Frost bidro ikke til lekkasjen.",
     "frost","lekkasjen","conflict","conflict"),
    ("Strømbruddet skyldtes bare lynnedslaget. Gravearbeidet bidro til strømbruddet.",
     "lynnedslaget","strømbruddet","conflict","conflict"),
    ("Den nye veien bidro til utflyttingen. Lavere husleie bidro til utflyttingen.",
     "den nye veien","utflyttingen","yes","no"),
    ("Rapporten omtaler både den nye veien og utflyttingen, uten å knytte dem sammen.",
     "den nye veien","utflyttingen","unknown","unknown")
]


def evaluate(predict):
    correct = wrong_definite = unknown = 0
    for text,x,y,a,b in ROWS:
        for question,label in [(f"Bidro {x} til {y}?",a),(f"Skyldtes {y} bare {x}?",b)]:
            r = predict(text,question)
            correct += r["status"]==label
            wrong_definite += r["status"] in ("yes","no") and r["status"]!=label
            unknown += r["status"]=="unknown"
    return dict(total=2*len(ROWS),correct=correct,wrong_definite=wrong_definite,unknown=unknown)


if __name__=="__main__":
    from functools import partial
    print(json.dumps(dict(base=evaluate(answer),expanded=evaluate(partial(answer,extended=True)))))
