"""Original paired synthetic long-context exercises, balanced answers."""
import argparse
import json
from pathlib import Path
from norwegian_syntax import SUBJECTS, group_for

PLACES=("skuffen","skapet","esken","hyllen","kurven","vesken")
COLORS=("rød","blå")
SEPARATOR=" Spørsmål til teksten: "


def records():
    for i,name in enumerate(SUBJECTS):
        for j,place in enumerate(PLACES):
            bucket=(i+j)%8
            split="test" if bucket==0 else "validation" if bucket==1 else "train"
            key=f"context-{i}-{j}"
            for color in COLORS:
                question=f"{name} la en {color} brikke i {place}."+SEPARATOR+f"Hvilken farge hadde brikken som {name} la i {place}? Svar med ett ord."
                yield {"id":f"context:{key}:{color}","kind":"quiz","language":"nb",
                       "title":"Norsk tekstforståelse: tidlig kildeopplysning",
                       "group_id":group_for(key,split),"canonical_fact_ids":["synthetic-"+key],
                       "approved":True,"public_content":True,
                       "source":{"url":"https://example.invalid/aha-context/"+key,
                                 "revision":"context-v1","rights":"Original synthetic fixture",
                                 "reviewer":"synthetic-generator"},
                       "content":{"question":question,"answer":color,
                                  "explanation":"Fargen står i den første setningen."}}


def write(path):
    rows=list(records())
    with Path(path).open("x",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print("Context exercises:",write(p.parse_args().out))
