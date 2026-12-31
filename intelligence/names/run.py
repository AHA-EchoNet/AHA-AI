"""Controlled name diversity, with identical per-step template order."""
import json
import random
import sys
from diagnostic.run import tasks
from semantic import study

TRAIN = "Eva Per Liv Jan Dina Ole Mia Leo Sara Kim Tone Nils Ada Finn Ida Bo Sigrid Anders Malin Petter Hanne Helge Ane Frank Else Ivar Runa Amir Mona Erik Pia Lars".split()
TEST = "Tu Ty Jo Li Ed Al Mo Lu Una Ulf Roy Siv Bea Teo Eil Kai Kristoffer Alexandra Benedikte Theodor Anniken Jonathan Nathalie Sebastian Fredrikke Aleksander Madeleine Benjamin Margrethe Christoffer Cornelia Elisabeth".split()


def split(length):
    from collections import defaultdict
    bins = defaultdict(list)
    for n in TEST:
        bins[length(n)].append(n)
    pairs = [(v[i],v[i+1]) for v in bins.values() for i in range(0,len(v)-1,2)]
    pairs.sort(key=lambda p:length(p[0]))
    k = min(len(pairs)//2,6)
    while k and any(length(a[0])==length(b[0]) for a,b in zip(pairs[:k],pairs[-k:])):
        k -= 1
    if not k:
        raise ValueError("No matched length strata")
    same = pairs[:k]+pairs[-k:]
    mixed = [p for (a,b),(c,d) in zip(pairs[:k],pairs[-k:]) for p in ((a,c),(b,d))]
    return same,mixed


def bank(pairs,other=False):
    for kind,t,y in tasks(pairs):
        if other:
            t = t.replace("hjalp","ringte").replace("kom","startet").replace("Kom","Startet")
            if kind=="identity":
                continue
        yield kind,t,y


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok = study.load(seed)
    state = torch.load("old/varied.pt",weights_only=True)
    lengths = {n:len(tok.encode(" "+n)) for n in TEST+TRAIN}
    same,mixed = split(lengths.__getitem__)
    report = dict(lengths=lengths,same=same,mixed=mixed)
    cache = {}
    def encode(t):
        if t not in cache:
            cache[t] = study.encode(tok,t)
        return cache[t]

    @torch.no_grad()
    def assess(tag):
        model.eval()
        report[tag] = {}
        for key,ps,other in [("same",same,False),("mixed",mixed,False),("verbs",same+mixed,True)]:
            items = list(bank(ps,other))
            rows = [encode(t) for _,t,_ in items]
            out = torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(out).all()
            hits = {k:[] for k in ("identity","actor","time")}
            for r,(k,_,y) in zip(out,items):
                hits[k].append(int(r[y]>r[1-y]))
            report[tag][key] = hits
            print("MICRO",seed,tag,key,len(ps),*map(sum,hits.values()))

    model.load_state_dict(state)
    assess("base")
    for count in (4,32):
        rng = random.Random(seed)
        model.load_state_dict(state)
        torch.manual_seed(seed)
        model.train()
        opt = torch.optim.AdamW(model.parameters(),lr=0.0005)
        for _ in range(200):
            # Identical template schedule, independently sampled distinct names.
            batch = list(bank([rng.sample(TRAIN[:count],2)]))
            logits = study.scores(model,[encode(t) for _,t,_ in batch])
            loss = torch.nn.functional.cross_entropy(logits,torch.tensor([y for _,_,y in batch]))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        assess(str(count))
    with open("names.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
