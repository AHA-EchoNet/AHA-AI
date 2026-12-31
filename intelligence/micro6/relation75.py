"""Standalone directional classifier for the restricted Micro 7.4 grammar."""
import json
import numpy as np
from voice74 import bank, TRAIN, TEST


def parse(text):
    statement, question = text.casefold().split(". ")
    first, cause, link, effect = question.removesuffix("?").split()
    words = statement.split()
    if (first,link)!=("førte","til") or cause==effect or not question.endswith("?"):
        raise ValueError("unsupported question")
    if words.count(cause)!=1 or words.count(effect)!=1 or set((words[0],words[-1]))!={cause,effect}:
        raise ValueError("ambiguous event")
    return (1 if words[0]==cause else -1), tuple(words[1:-1])


def train(data):
    pairs = [(parse(s), 1 if y else -1) for a,b,y in data for s in (a,b)]
    vocab = sorted(set().union(*(terms for (_,terms),_ in pairs)))
    def vector(order,terms):
        return order*np.array([1]+[int(t in terms) for t in vocab])
    X = np.stack([vector(*x) for x,_ in pairs])
    weights = np.linalg.solve(X.T@X+np.eye(X.shape[1]), X.T@np.array([y for _,y in pairs]))
    supported = {terms for (_,terms),_ in pairs}
    def predict(text):
        try:
            order,terms = parse(text)
        except ValueError:
            return None
        if terms not in supported:
            return None
        return bool(vector(order,terms)@weights > 0)
    return predict, dict(zip(["order"]+vocab,weights.tolist()))


def score(data,predict):
    outputs = [[predict(s) for s in (a,b)] for a,b,_ in data]
    hits = np.array([[p==y for p in pair] for pair,(_,_,y) in zip(outputs,data)])
    return dict(total=hits.size, correct=int(hits.sum()),
                abstain=sum(p is None for pair in outputs for p in pair),
                complete=int(hits.reshape(-1,8).all(1).sum()))


def run():
    base = list(bank(TRAIN))
    novel = list(bank(TEST,True))
    result = {}
    for name,data in (("original",base),("expanded",base+list(bank(TRAIN,True)))):
        model,weights = train(data)
        unseen = [(a.replace("utløste","skapte"),b.replace("ble utløst av","skyldtes"),y)
                  for a,b,y in novel]
        result[name] = dict(training=2*len(data),weights=weights,
            known=score(list(bank(TEST)),model),transfer=score(novel,model),
            unseen=score(unseen,model))
    return result


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
