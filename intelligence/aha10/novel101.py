"""Extra phrasings outside both training question banks."""
import random
import json
import sys
from expand101 import enable,d
from chat10 import load,generate
from export10 import quantize

if __name__=="__main__":
    enable()
    m = load(sys.argv[1],True)
    quantize(m)
    rng = random.Random(11203)
    results = {}
    for template,city in [("hvor er {} hjemme ?",True),("hvilken by holder {} til i ?",True),
                          ("kan du si hvilket yrke {} har ?",False),("hva har {} som yrke ?",False)]:
        hits = 0
        for _ in range(50):
            s,_,_ = d.make(rng,True)
            words = d.tokens(s)
            name = rng.choice(list(dict.fromkeys(w for w in words if w in d.NAMES)))
            start = words.index(name)
            pair = [next(w for w in words[start:] if w in bank) for bank in (d.CITIES,d.JOBS)]
            hits += generate(m,s,template.format(name))==d.response(name,pair,city)
        results[template] = hits
    print(json.dumps(results))
