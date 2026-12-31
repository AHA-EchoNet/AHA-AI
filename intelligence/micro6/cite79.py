"""Synthetic sentence supervision. Evaluate answer AND exact citation set."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from evidence76 import answer
from tri78 import fit

TRAIN = "regnet vinden kulda varmen flommen frosten raset skaden".split()
TEST = "kortslutningen overbelastningen lynnedslaget jordfeilen strømbruddet stansen alarmen utkoblingen".split()


def cases(words, novel=False):
    for i,x in enumerate(words):
        y,z,w = (words[(i+j)%len(words)] for j in (4,1,5))
        for passive in (False,True):
            def sentence(a,b,neg=False):
                n = " ikke" if neg else ""
                if passive:
                    verb = "utløst" if novel else "forårsaket"
                    return f"{b.capitalize()} ble{n} {verb} av {a}."
                verb = "skapte" if novel else "utløste"
                return f"{a.capitalize()} {verb}{n} {b}."
            pos,neg = sentence(x,y),sentence(x,y,True)
            for label,targets in (("yes",[pos]),("no",[neg]),("unknown",[]),
                                  ("conflict",[pos,neg])):
                lines = [sentence(z,y),sentence(x,w),sentence(y,x)] + targets
                k = i%len(lines)
                lines = lines[k:]+lines[:k]
                yield lines,x,y,label,[j for j,s in enumerate(lines) if s in targets]


def align(s,x,y):
    words = s.casefold().rstrip(".").split()
    order = int(x in words and y in words)
    direction = order*(1 if words[0]==x else -1)
    passive = int("ble" in words)
    neg = int("ikke" in words)
    return np.array([order,direction,direction*passive,neg,order*neg,passive],float)


def combine(votes):
    labels = set(votes)-{2}
    label = {0:"yes",1:"no"}[next(iter(labels))] if len(labels)==1 else (
        "conflict" if labels else "unknown")
    return label,[i for i,p in enumerate(votes) if p!=2]


def challenge():
    x,y = "kortslutningen","strømbruddet"
    distractor = "Uværet utløste alarmen."
    for s,label in [
        ("Strømbruddet skyldtes kortslutningen.","yes"),
        ("Strømbruddet skyldtes ikke kortslutningen.","no"),
        ("Ifølge rapporten utløste kortslutningen strømbruddet.","yes"),
        ("Kortslutningen førte til strømbruddet i bygget.","yes"),
        ("Kortslutningen utløste neppe strømbruddet.","unknown"),
        ("Kortslutningen kan ha utløst strømbruddet.","unknown"),
        ("Kortslutningen kom etter strømbruddet.","unknown"),
        ("Verken kortslutningen eller uværet utløste strømbruddet.","no"),
    ]:
        yield [distractor,s],x,y,label,([] if label=="unknown" else [1])


def evaluate(features):
    train = list(dict.fromkeys((s,x,y) for lines,x,y,_,_ in cases(TRAIN) for s in lines))
    labels = [("yes","no","unknown").index(answer([s],x,y)[0]) for s,x,y in train]
    model = fit(np.stack([features(*row) for row in train]),labels)
    counts = dict(train=len(train),correct=0,exact=0,by_label={})
    for lines,x,y,label,ids in cases(TEST,True):
        pred,refs = combine(model(np.stack([features(s,x,y) for s in lines])))
        exact = pred==label and refs==ids
        counts["correct"] += int(pred==label)
        counts["exact"] += int(exact)
        counts["by_label"][label] = counts["by_label"].get(label,0)+int(exact)
    counts["challenge_exact"] = sum(int(combine(model(np.stack(
        [features(s,x,y) for s in lines])))==(label,ids))
        for lines,x,y,label,ids in challenge())
    return counts


def run(root):
    from functools import lru_cache
    from aha_tokenizer import load
    from causal73 import observe
    from reference72 import read_weights
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    results = dict(test=64,alignment=evaluate(align),seeds={})
    for seed,info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        @lru_cache(None)
        def hidden(s,x,y):
            return observe(tok,w,f"{s} Førte {x} til {y}?")[0]
        results["seeds"][seed] = dict(frozen=evaluate(hidden),
            hybrid=evaluate(lambda *r: np.r_[hidden(*r),align(*r)]))
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
