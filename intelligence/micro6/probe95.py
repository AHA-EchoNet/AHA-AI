"""Separate wording probe. Source sentences are fictional."""
from causes94 import answer
import json

CASES = [
    ("Fuktig luft og dårlig ventilasjon bidro til muggveksten.","fuktig luft","muggveksten","yes","no"),
    ("Muggveksten hadde to årsaker, fuktig luft og dårlig ventilasjon.","fuktig luft","muggveksten","yes","no"),
    ("Trykkfallet skyldtes ikke pumpen, men ventilen.","ventilen","trykkfallet","yes","unknown"),
    ("Trykkfallet skyldtes ikke pumpen, men ventilen.","pumpen","trykkfallet","no","no"),
    ("Tørken var en medvirkende årsak til avlingssvikten.","tørken","avlingssvikten","yes","unknown"),
    ("Lav temperatur var én av flere årsaker bak produksjonsfallet.","lav temperatur","produksjonsfallet","yes","no"),
    ("Det kan ikke utelukkes at vinden bidro til skaden.","vinden","skaden","unknown","unknown"),
    ("Raset skyldtes bare erosjonen.","erosjonen","raset","yes","yes"),
    ("Det var utelukkende erosjonen som utløste raset.","erosjonen","raset","yes","yes"),
    ("Køen skyldtes veiarbeidet. Køen skyldtes ikke veiarbeidet.","veiarbeidet","køen","conflict","conflict"),
    ("Veiarbeidet bidro til køen? Saken ble ikke avklart.","veiarbeidet","køen","unknown","unknown"),
    ("Regnet alene var nok til å fylle dammen. Ingen andre faktorer ble undersøkt.","regnet","fyllingen av dammen","yes","unknown"),
]


def run(extended):
    correct = definite_errors = missed = 0
    for text,x,y,a,b in CASES:
        for question,label in [(f"Bidro {x} til {y}?",a),(f"Var {x} den eneste årsaken til {y}?",b)]:
            status = answer(text,question,extended=extended)["status"]
            correct += status==label
            definite_errors += status in ("yes","no") and status!=label
            missed += status=="unknown" and label!="unknown"
    return dict(total=len(CASES)*2,correct=correct,wrong_definite=definite_errors,missed=missed)


if __name__=="__main__":
    print(json.dumps(dict(base=run(False),expanded=run(True))))
