"""Release metrics for the quantized, name-marked dialogue model."""
import hashlib
import json
from pathlib import Path
import random
import sys
from chat10 import evaluate,generate,load
from dialogue import turns,NAMES,CITIES,JOBS
from evaluate10 import paired
from export10 import quantize


def check(model):
    rng = random.Random(2811)
    stats = {k:[0,0] for k in ("follow","profile","direct")}
    for _ in range(400):
        s,q,a = turns(rng,True)
        k = "follow" if q.count("?")==2 else ("profile" if q.startswith("fortell") else "direct")
        stats[k][1] += 1
        stats[k][0] += int(generate(model,s,q)==a)
    return stats


def stress(model):
    rng = random.Random(8771)
    stats = {}
    for template,city in [("hva er yrket til {} ?",False),("kan du si meg hvor {} bor ?",True),
                          ("hva jobber {} med ?",False),("hvilken by er {} hjemme i ?",True),
                          ("hva er {} sitt yrke ?",False)]:
        hits = 0
        for i in range(40):
            a,b = rng.sample(NAMES,2)
            x,y = rng.sample(CITIES,2)
            u,v = rng.sample(JOBS,2)
            s = f"{a} bor i {x} og er {u}. {b} bor i {y} og er {v}."
            name = (a,b)[i%2]
            expected = name+(" bor i "+(x,y)[i%2] if city else " er "+(u,v)[i%2])+" ."
            hits += int(generate(model,s,template.format(name))==expected)
        stats[template] = [hits,40]
    return stats


if __name__=="__main__":
    path = Path(sys.argv[1])
    m = load(path,True)
    quantize(m)
    print(json.dumps(dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        exact=evaluate(m,715,200),both_of_100=paired(m),turns=check(m),stress=stress(m))))
