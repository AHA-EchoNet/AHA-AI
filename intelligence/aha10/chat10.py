"""Greedy autoregressive inference. No retrieval or answer templates."""
import json
import random
import sys
import numpy as np
from dialogue import VOCAB,IDS,UNKNOWN,make,prompt
from transformer import Decoder


def load(path,focus=False):
    model = Decoder(len(VOCAB))
    model.focus = focus
    if path:
        with np.load(path,allow_pickle=False) as z:
            if z['vocab_order'].tolist()!=VOCAB:
                raise ValueError("vocabulary")
            for k,w in model.p.items():
                if z[k].shape!=w.shape or not np.isfinite(z[k]).all():
                    raise ValueError(k)
                w[:] = z[k]
    return model


def generate(model,source,question,limit=9):
    ids = prompt(source,question,model.focus)
    words = []
    for _ in range(limit):
        nxt = int(model.forward(np.array([ids])).argmax())
        if nxt==IDS["<slutt>"]:
            return " ".join(words)
        ids.append(nxt)
        words.append(VOCAB[nxt])
    return None


def evaluate(model,seed=2026,count=100):
    result = {}
    for novel in (False,True):
        rng = random.Random(seed)
        hits = dict(city=[0,0],job=[0,0],unknown=[0,0])
        for _ in range(count):
            source,q,a = make(rng,held=True,novel=novel)
            pred = generate(model,source,q)
            key = "unknown" if a==UNKNOWN else ("city" if " bor i " in a else "job")
            hits[key][0] += int(pred==a)
            hits[key][1] += 1
        result["novel" if novel else "familiar"] = hits
    return result


if __name__=="__main__":
    model = load(sys.argv[1],"--focus" in sys.argv)
    if len(sys.argv)>=4:
        print(generate(model,sys.argv[2],sys.argv[3]))
    else:
        print(json.dumps(evaluate(model)))
