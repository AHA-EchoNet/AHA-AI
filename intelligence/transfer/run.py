import random
import sys
import json
from semantic import study


def blocks(test=False):
    names = "Hedda Bjørn Selim Pia Trine Åse Rune Magne Lise Odd".split() if test else "Else Geir Vera Knut Unni Peder Rolf Maja".split()
    verbs = "hostet gråt ringte klatret".split() if test else "smilte malte trente ropte".split()
    for i,a in enumerate(names):
        for j,v in enumerate(verbs):
            b = names[(i+j+1)%len(names)]
            prefix = ["", "I går: ", "På mandag: ", "Etter skolen: "][j]
            for direct in (True,False):
                x,y = (a,b) if direct else (b,a)
                truth = "sant" if direct else "usant"
                q = f"Er det {truth} at {a} {v}?"
                if test:
                    q = f"Er påstanden om at {a} {v} {'riktig' if direct else 'feil'}?"
                for pos in (True,False):
                    label = int(pos!=direct)
                    first,last = (a,b) if pos else (b,a)
                    order = "før" if pos else "etter"
                    time = [f"{a} kom {order} {b}.",f"{first} kom først og {last} sist.",
                            f"{last} ankom etter {first}.",f"{first} ankom før {last}."][j]
                    neg = f"{a} {v}{'' if pos else ' ikke'}."
                    group = f"{a} var med. {'Alle' if pos else 'Ingen'} som var med {v}."
                    tq = f"Kom {x} før {y}?"
                    if test:
                        time = f"Først kom {first}. Deretter kom {last}."
                        tq = f"Var {x} tidligere ute enn {y}?"
                        neg = f"På tirsdag {v} {a}{'' if pos else ' ikke'}."
                        group = f"{a} var i salen. {'Alle' if pos else 'Ingen'} i salen {v}."
                    p = "" if test else prefix
                    yield [(p+t+" "+question,label) for t,question in [(time,tq),(neg,q),(group,q)]]


def batches(seed):
    pool = list(blocks())
    rng = random.Random(seed)
    for _ in range(180):
        k = rng.randrange(len(pool)//4)*4
        yield [item for row in pool[k:k+4] for item in row]


def main(seed):
    import torch
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    model,tok = study.load(seed)
    model.train()
    opt = torch.optim.AdamW(model.parameters(),lr=0.0003)
    encoded = {t:study.encode(tok,t) for row in blocks() for t,_ in row}
    for batch in batches(seed):
        logits = study.scores(model,[encoded[t] for t,_ in batch])
        loss = torch.nn.functional.cross_entropy(logits,torch.tensor([y for _,y in batch]))
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        opt.step()
    torch.save(model.state_dict(),"varied.pt")
    test = list(blocks(True))
    assert not ({t for row in test for t,_ in row} & (set(encoded)|set(dict(study.training()))))
    results = {}
    for arm in ("varied","old/trained","initial"):
        if arm=="initial":
            model,_ = study.load(seed)
        else:
            model.load_state_dict(torch.load(arm+".pt",weights_only=True))
        model.eval()
        results[arm] = {}
        for topic,items in zip(("time","negative","group"),zip(*test)):
            rows = [study.encode(tok,t) for t,_ in items]
            with torch.no_grad():
                out = torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(out).all()
            hits = [int(r[y]>r[1-y]) for r,(_,y) in zip(out,items)]
            pairs = [sum(hits[i:i+2]) for i in range(0,len(hits),2)]
            print("MICRO",seed,arm,topic,sum(hits),pairs.count(2),pairs.count(0))
            results[arm][topic] = hits
    with open("transfer.json","w") as f:
        json.dump(results,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
