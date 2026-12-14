"""Independent evaluation by exact complete answer, with paired interventions."""
import json
import sys
from chat10 import load,evaluate,generate
import random


def paired(model):
    rng = random.Random(371)
    counts = dict(city=0,job=0)
    for i in range(100):
        from dialogue import NAMES,CITIES,JOBS
        x,y = rng.sample(NAMES,2)
        a,b = rng.sample(CITIES,2)
        c,d = rng.sample(JOBS,2)
        for key in counts:
            city = key=="city"
            who = x if i%2==0 else y
            q = f"hvor bor {who} ?" if city else f"hva jobber {who} som ?"
            hits = []
            for swap in (0,1):
                places = (b,a) if swap and city else (a,b)
                jobs = (d,c) if swap and not city else (c,d)
                s = f"{x} bor i {places[0]} og er {jobs[0]} . {y} bor i {places[1]} og er {jobs[1]} ."
                expected = f"{who} bor i {places[i%2]} ." if city else f"{who} er {jobs[i%2]} ."
                hits.append(generate(model,s,q)==expected)
            counts[key]+=int(all(hits))
    return counts


def run(path,focus=False):
    m = load(path,focus)
    return dict(exact=evaluate(m,seed=715,count=200),both_of_100=paired(m))


if __name__=="__main__":
    print(json.dumps(run(sys.argv[1] if len(sys.argv)>1 else None,"--focus" in sys.argv)))
