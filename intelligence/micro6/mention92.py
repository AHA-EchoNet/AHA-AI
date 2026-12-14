"""Evaluate topic-matched training augmentation."""
import json
from pathlib import Path
import sys
import numpy as np
from hybrid90 import encoders, samples, topics, scores, measure
from challenge91 import challenges
from topics92 import CASES,extra


def banks():
    old,swap,mention,_ = challenges()
    fresh = [r for t in CASES for r in samples(t,[3])]
    return dict(previous=old,unrelated=swap,mention=mention,matched=fresh)


def run(models):
    base = [r for t in topics() for r in samples(t,range(3))]
    more = [r for t in topics() for r in samples(extra(t),range(3))]
    result = {}
    tests = banks()
    data = sum(tests.values(),[])
    for key,train in (("base",base),("expanded",base+more)):
        result[key] = {}
        for method,logits in scores(train,data,models).items():
            report = {}
            i = 0
            for name,rows in tests.items():
                y = np.array([r[2] for r in rows])
                p = logits[i:i+len(rows)].argmax(1)
                report[name] = measure(y,p)
                i += len(rows)
            result[key][method] = report
    return result


if __name__=="__main__":
    print(json.dumps(run(encoders(Path(sys.argv[1])))))
