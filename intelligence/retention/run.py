"""Factorial retention study. No model selection on the test set."""
import random, json, sys
from roles.run import cases, schedule, TEST
from transfer.run import blocks
from semantic import study

FINAL = [("filmet","filmet"),("intervjuet","intervjuet"),("valgte","valgt"),("så","sett")]


def batches(seed,replay):
    rng = random.Random(seed+1000)
    old = list(zip(*blocks()))
    for i,rows in enumerate(schedule(seed,8)):
        if replay:
            # Keep one direction per voice, alternating by step.
            keep = [r for j,r in enumerate(rows) if (j//4)%2 == (i//8)%2]
            batch = [(t,y) for _,t,y in keep]
            for j in range(4):
                pool = old[(i+j)%3]
                k = rng.randrange(0,len(pool),4)
                batch.extend(pool[k:k+2])
            yield batch
        else:
            yield [(t,y) for _,t,y in rows]


def tests():
    return [list(x) for x in zip(*blocks(True))]+[[
        (t,y) for verb in FINAL for a,b in zip(TEST[::2],TEST[1::2])
        for _,t,y in cases(a,b,verb)]]


def passes(base,end):
    return (all(a>=b-8 for a,b in zip(end[:3],base[:3]))
            and end[3]>=max(564,base[3]+31))


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok = study.load(seed)
    state = torch.load("old/varied.pt",weights_only=True)
    cache = {}
    def enc(t):
        if t not in cache:
            cache[t]=study.encode(tok,t)
        return cache[t]
    banks=tests()
    report={}
    @torch.no_grad()
    def assess(tag,step):
        model.eval()
        hits=[]
        for bank in banks[:4 if step in (0,200) else 3]:
            rows=[enc(t) for t,y in bank]
            out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(out).all()
            hits.append([int(r[y]>r[1-y]) for r,(_,y) in zip(out,bank)])
        report.setdefault(tag,{})[step]=hits
        model.train()
        return list(map(sum,hits))

    model.load_state_dict(state)
    base=assess("base",0)
    with open("old/transfer.json") as f:
        prior=json.load(f)["varied"]
    assert report["base"][0][:3]==[prior[k] for k in ("time","negative","group")]
    print("MICRO",seed,"base",*base)
    for rate in (1,5):
        for replay in (False,True):
            tag=str(rate)+("mix" if replay else "pure")
            model.load_state_dict(state)
            torch.manual_seed(seed)
            opt=torch.optim.AdamW(model.parameters(),lr=rate/10000)
            trace=[]
            for step,batch in enumerate(batches(seed,replay),1):
                out=study.scores(model,[enc(t) for t,y in batch])
                loss=torch.nn.functional.cross_entropy(out,torch.tensor([y for _,y in batch]))
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                if step in (50,100,200):
                    trace.extend(assess(tag,step))
            print("MICRO",seed,tag,*trace,int(passes(base,trace[-4:])))
    with open("retention.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
