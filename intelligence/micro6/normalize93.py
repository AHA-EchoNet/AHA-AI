"""Closed grammar for question orientation. Use only for single-cause examples."""
import json
from pathlib import Path
import re
import sys
import numpy as np
from hybrid90 import FORMS, scores, encoders, samples, topics, measure
from mention92 import banks
from topics92 import extra


def parse(q):
    for pair in FORMS:
        for flip,pattern in enumerate(pair):
            regex = re.escape(pattern).replace(r"\{x\}",r"(?P<x>[^\W\d_]+)").replace(
                r"\{y\}",r"(?P<y>[^\W\d_]+)")
            m = re.fullmatch(regex,q,re.I)
            if m and m["x"].casefold()!=m["y"].casefold():
                return m["x"].casefold(),m["y"].casefold(),flip
    raise ValueError("unsupported question")


def normalize(row):
    q,text,label = row
    x,y,flip = parse(q)
    return (FORMS[0][0].format(x=x,y=y),text,2 if label==2 else label^flip),flip


def compare(train,data,models):
    normalized = list(dict.fromkeys(normalize(row)[0] for row in train))
    test,flips = zip(*(normalize((q,text,2)) for q,text,_ in data))
    out = {}
    for method,logits in scores(normalized,list(test),models).items():
        labels = logits.argmax(1)
        out[method] = np.where(labels==2,2,labels^np.array(flips))
    return out


def evaluate(models,tests):
    train = [r for t in topics() for r in samples(t,[0])]
    more = [r for t in topics() for r in samples(extra(t),[0])]
    data = sum(tests.values(),[])
    results = {}
    for name,rows in (("base",train),("expanded",train+more)):
        results[name] = {}
        for k,p in compare(rows,data,models).items():
            i = 0
            results[name][k] = {}
            for task,bank in tests.items():
                y = np.array([r[2] for r in bank])
                results[name][k][task] = measure(y,p[i:i+len(bank)])
                i += len(bank)
    return results


if __name__=="__main__":
    print(json.dumps(evaluate(encoders(Path(sys.argv[1])),banks())))
