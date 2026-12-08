"""Synthetic dialogue updates: distinguish first and corrected statements."""
import argparse
import json
from pathlib import Path
from norwegian_syntax import SUBJECTS, group_for

OBJECTS=("brikken","koppen","esken","vesken","boken","mappen")
COLORS=(("rød","blå"),("blå","rød"))


def records():
    for i,name in enumerate(SUBJECTS):
        other=SUBJECTS[(i+1)%len(SUBJECTS)]
        for j,obj in enumerate(OBJECTS):
            bucket=(i+j)%8
            split="test" if bucket==0 else "validation" if bucket==1 else "train"
            key=f"dialogue-{i}-{j}"
            group=group_for(key,split)
            for k,(old,new) in enumerate(COLORS):
                # Use invariant quoted labels; no adjective-gender shortcuts.
                history=(f"{name}: Fargen på {obj} er «{old}». "
                         f"{name}: Jeg retter opplysningen. Fargen er «{new}». "
                         f"{other}: På min egen ting er fargen «{old}».")
                for t,when in enumerate(("før rettelsen","etter rettelsen")):
                    question=(f"Samtale: {history} Spørsmål: Hvilken farge oppga {name} "
                              f"for {obj} {when}? Svar med ett ord.")
                    yield {"id":f"grammar:dialogue:{key}:{k}:{t}","kind":"quiz","language":"nb",
                           "title":"Norsk samtaleforståelse: "+when,
                           "group_id":group,"canonical_fact_ids":["synthetic-"+key],
                           "approved":True,"public_content":True,
                           "source":{"url":"https://example.invalid/aha-dialogue/"+key,
                                     "revision":"dialogue-v1","rights":"Original synthetic fixture",
                                     "reviewer":"synthetic-generator"},
                           "content":{"question":question,"answer":old if t==0 else new,
                                      "explanation":"Svaret følger den etterspurte talerens opplysning på riktig tidspunkt."}}


def write(path):
    rows=list(records())
    with Path(path).open("x",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print("Dialogue exercises:",write(p.parse_args().out))
