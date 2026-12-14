import random
import json
import sys
import places102 as p
import chat10
from export10 import quantize


def run(path,count=300):
    p.enable()
    chat10.prompt = p.prompt
    m = chat10.load(path,True)
    quantize(m)
    results = {}
    for title,gen in [('places',p.example),('people',p.old.scenario)]:
        rng = random.Random(5002)
        stats = {}
        for _ in range(count):
            s,q,a = gen(rng,True)
            pred = chat10.generate(m,s,q,12)
            for key in ('all', 'follow' if q.count('?')>1 else 'direct',
                        'unknown' if a==p.d.UNKNOWN else 'known'):
                hits = stats.setdefault(key,[0,0])
                hits[0]+=int(a==pred)
                hits[1]+=1
        results[title]=stats
    return results


if __name__=="__main__":
    print(json.dumps(run(sys.argv[1])))
