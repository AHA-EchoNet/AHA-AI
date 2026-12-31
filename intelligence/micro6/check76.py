from pathlib import Path
import sys
from evidence76 import route

CASES = [
    ("historie-production/gamle_radhus.json","Brannen i 1996","utløste","rekonstruksjon"),
    ("by/america/brazil/criciuma/places_criciuma_04/criciuma_paco_municipal.json",
     "Skadene","førte til","at bygningen måtte stenges"),
    ("by/oslo/places/barcode.json","Prosjektet","utløste","omfattende protester"),
]


def check(root):
    for file,a,v,b in CASES:
        sentence = f"{a} {v} {b}."
        if sentence not in (root/"data/places"/file).read_text():
            raise ValueError(file)
        for x,y,expected in [(a,b,"yes"),(b,a,"unknown")]:
            status,ids = route([sentence],f"Førte {x} til {y}?",lambda: None)
            if status!=expected:
                raise ValueError((file,status))
            print(file,status,ids)


if __name__=="__main__":
    check(Path(sys.argv[1]))
