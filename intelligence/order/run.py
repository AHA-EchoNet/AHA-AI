from semantic import study
from transfer.run import blocks
import sys, random, json


def cases(test):
    names = ("Tove Arne Silje Erik Nora Lars Mina Jon Kari Emil" if test else
             "Else Geir Vera Knut Unni Peder Rolf Maja").split()
    for i,a in enumerate(names):
        for step in (1,2,3):
            b,c = [names[(i+k*step)%len(names)] for k in (1,2)]
            for kind in ("before","ends","chain","events"):
                for reverse in (False,True):
                    x,y = (b,a) if reverse else (a,b)
                    for swap in (False,True):
                        f,l = (b,a) if swap else (a,b)
                        if kind=="before":
                            text = f"{a} kom {'etter' if swap else 'før'} {b}. Kom {x} før {y}?"
                        elif kind=="ends":
                            text = f"{f} kom først og {l} sist. Kom {x} først?"
                        elif kind=="chain":
                            text = f"{f} kom før {c}. {c} kom før {l}. Kom {x} før {y}?"
                        else:
                            text = f"{l} løp etter {c}. {c} løp etter {f}. Løp {y} etter {x}?"
                        yield kind,text,int(swap!=reverse)


def main(seed):
    import torch
    torch.set_num_threads(2)
    torch.manual_seed(seed)
    model,tok = study.load(seed)
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    pool = list(cases(False))
    replay = list(blocks())
    cache = {}
    def encode(t):
        if t not in cache:
            cache[t] = study.encode(tok,t)
        return cache[t]

    def assess():
        model.eval()
        results = {}
        banks = {k:[(t,y) for topic,t,y in cases(True) if k==topic]
                 for k in ("before","ends","chain","events")}
        banks.update(zip(("time","negative","group"),zip(*blocks(True))))
        with torch.no_grad():
            for k,items in banks.items():
                rows = [encode(t) for t,y in items]
                logits = torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
                assert torch.isfinite(logits).all()
                hits = [int(r[y]>r[1-y]) for r,(_,y) in zip(logits,items)]
                results[k] = hits
                pairs = [sum(hits[i:i+2]) for i in range(0,len(hits),2)]
                print("MICRO",seed,k,sum(hits),pairs.count(2),pairs.count(0),
                      sum(all(hits[i:i+4]) for i in range(0,len(hits),4)))
        return results

    before = assess()
    with open("old/transfer.json") as fh:
        prior = json.load(fh)["varied"]
    assert all(before[k]==v for k,v in prior.items())
    rng = random.Random(seed)
    model.train()
    opt = torch.optim.AdamW(model.parameters(),lr=0.0001)
    for _ in range(180):
        batch = []
        for i in rng.sample(range(0,len(pool),4),2):
            batch.extend((t,y) for _,t,y in pool[i:i+4])
        j = rng.randrange(0,len(replay),4)
        batch.extend(replay[j+i][1+i%2] for i in range(4))
        out = study.scores(model,[encode(t) for t,y in batch])
        loss = torch.nn.functional.cross_entropy(out,torch.tensor([y for t,y in batch]))
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        opt.step()
    after = assess()
    torch.save(model.state_dict(),"order.pt")
    with open("order.json","w") as f:
        json.dump(dict(before=before,after=after),f)


if __name__=="__main__":
    main(int(sys.argv[1]))
