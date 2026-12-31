import json
import random
import sys
from expand101 import enable,scenario,NEW
from export10 import quantize
from chat10 import load,generate
from release10 import stress
from dialogue import NAMES,CITIES,JOBS,tokens

if __name__=="__main__":
    enable()
    m = load(sys.argv[1],True)
    quantize(m)
    rng = random.Random(9681)
    added = set(" ".join(NEW).split())
    report = {}
    for _ in range(500):
        s,q,a = scenario(rng,True)
        pred = generate(m,s,q)
        tags = ["all","follow" if q.count("?")==2 else "direct"]
        if set(tokens(a))&added:
            tags.append("new_answer_words")
        for key in tags:
            hits = report.setdefault(key,[0,0])
            hits[0]+=int(pred==a)
            hits[1]+=1
    print(json.dumps(dict(held=report,stress=stress(m))))
