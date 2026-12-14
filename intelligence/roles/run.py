import json, random, sys
from semantic import study
from transfer.run import blocks
from names.run import TRAIN, TEST

VERBS = [("hjalp","hjulpet"),("fulgte","fulgt"),("stoppet","stoppet"),
         ("besøkte","besøkt"),("støttet","støttet"),("hentet","hentet"),
         ("varslet","varslet"),("trøstet","trøstet")]
UNSEEN = [("reddet","reddet"),("vekket","vekket"),("inviterte","invitert"),("fant","funnet")]


def cases(a,b,verb):
    past,part = verb
    for passive in (False,True):
        for x,y in ((a,b),(b,a)):
            p = f"{y} ble {part} av {x}." if passive else f"{x} {past} {y}."
            for q in (a,b):
                yield "actor",f"{p} Var det {q} som {past}?",int(q!=x)
                yield "target",f"{p} Ble {q} {part}?",int(q!=y)


def schedule(seed,n):
    rng = random.Random(seed)
    for step in range(200):
        yield list(cases(*rng.sample(TRAIN,2),VERBS[step%n]))


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok = study.load(seed)
    state = torch.load("old/varied.pt",weights_only=True)
    tests = {k:list(v) for k,v in zip(("time","negative","group"),zip(*blocks(True)))}
    for label,verbs in [("known",VERBS[:1]),("new",UNSEEN)]:
        tests[label] = [(t,y) for v in verbs for a,b in zip(TEST[::2],TEST[1::2])
                        for _,t,y in cases(a,b,v)]
    cache = {}
    def enc(t):
        if t not in cache:
            cache[t]=study.encode(tok,t)
        return cache[t]
    results = {}
    for n in (0,1,8):
        model.load_state_dict(state)
        torch.manual_seed(seed)
        model.train()
        if n:
            opt = torch.optim.AdamW(model.parameters(),lr=0.0005)
            for batch in schedule(seed,n):
                out = study.scores(model,[enc(t) for _,t,_ in batch])
                loss = torch.nn.functional.cross_entropy(out,torch.tensor([y for _,_,y in batch]))
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
                opt.step()
        model.eval()
        result = results[n] = {}
        with torch.no_grad():
            for k,items in tests.items():
                rows=[enc(t) for t,y in items]
                out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
                assert torch.isfinite(out).all()
                result[k]=[int(r[y]>r[1-y]) for r,(_,y) in zip(out,items)]
        if not n:
            with open("old/transfer.json") as f:
                assert all(result[k]==v for k,v in json.load(f)["varied"].items())
        h=result["new"]
        print("MICRO",seed,n,*[sum(r) for r in result.values()],
              sum(h[::2]),sum(h[1::2]),sum(x for i,x in enumerate(h) if i%16<8),
              sum(all(h[i:i+16]) for i in range(0,len(h),16)))
    with open("roles.json","w") as f:
        json.dump(results,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
