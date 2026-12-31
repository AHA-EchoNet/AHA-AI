"""Change one field and keep the rest fixed. Score both answers together."""
import random
import json
import sys
import places102 as p
import chat10
from export10 import quantize


def evaluate(path):
    p.enable()
    chat10.prompt = p.prompt
    model = chat10.load(path,True)
    quantize(model)
    rng = random.Random(806)
    results = {}
    for mode in ("year","city","both"):
        hits = 0
        for i in range(100):
            x,y = rng.sample(p.SITES,2)
            c = rng.sample(p.d.CITIES,2)
            t = rng.sample(p.YEARS,2)
            subject = (x,y)[i%2]
            q = {"year":"når åpnet ","city":"hvor ligger ","both":"fortell om "}[mode]+subject+" ?"
            pair = []
            for swap in (False,True):
                cities = c[::-1] if swap and mode!="year" else c
                years = t[::-1] if swap and mode!="city" else t
                s = " ".join(f"{name} ligger i {cities[j]} og åpnet i {years[j]} ."
                             for j,name in enumerate((x,y)))
                city,year = cities[i%2],years[i%2]
                expected = subject+" "+dict(city=f"ligger i {city}",year=f"åpnet i {year}",
                    both=f"ligger i {city} og åpnet i {year}")[mode]+" ."
                pair.append(chat10.generate(model,s,q,12)==expected)
            hits+=int(all(pair))
        results[mode] = [hits,100]
    return results


if __name__=="__main__":
    print(json.dumps(evaluate(sys.argv[1])))
