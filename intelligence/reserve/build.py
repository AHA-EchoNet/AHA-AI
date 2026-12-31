"""Materialize once after training. Never consumed by the training workflow."""
import hashlib
import json
import random
import sys
from pathlib import Path


def build(rng):
    names = "Siri Omar Ane Tuva Amir Lars Pål Ylva Kari Espen Selma Arne Tom Ada Mona Eirik".split()
    verbs = "klappet jublet vinket skrev tegnet snakket bukket plystret".split()
    rows = []
    choices = [(a,b) for a in names for b in names if a != b]
    for i, (a,b) in enumerate(rng.sample(choices,40)):
        c = rng.choice([x for x in names if x not in (a,b)])
        v = rng.choice(verbs)
        families = [
            ("tid", f"{a} kom før {b}, som kom før {c}.",
             f"{c} kom før {b}, som kom før {a}.",f"Kom {c} etter {a}?"),
            ("negasjon",f"{a} {v}, men {b} gjorde det ikke.",
             f"{b} {v}, men {a} gjorde det ikke.",f"Var det {a} som {v}?"),
            ("mengde",f"{a} og {b} var på laget. Hver eneste spiller på laget {v}.",
             f"{a} og {b} var på laget. Ikke en eneste spiller på laget {v}.", f"{a} {v}. Stemmer det?")]
        for topic, pos, neg, query in families:
            for text, answer in [(pos,"Ja"),(neg,"Nei")]:
                rows.append((f"{topic}-{i}", text+" "+query, answer))
    if len({text for _,text,_ in rows}) != 240:
        raise ValueError("Duplicate items")
    rng.shuffle(rows)
    return rows


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    dest.mkdir()
    rows = build(random.SystemRandom())
    for name, records in [
        ("questions", [dict(id=str(i),schema="aha/1",world="språk",mode="closed",
                            sources={},options=["Ja","Nei"],question=q)
                       for i,(_,q,_) in enumerate(rows)]),
        ("key", [dict(id=str(i),pair=p,answer=a) for i,(p,_,a) in enumerate(rows)])]:
        data = "".join(json.dumps(r)+"\n" for r in records).encode()
        (dest/(name+".jsonl")).write_bytes(data)
        print("RESERVE",name,len(records),hashlib.sha256(data).hexdigest())
