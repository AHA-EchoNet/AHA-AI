"""Fixed horizon, validation-only checkpoint choice, then independent scoring."""
import json, re, sys
from pathlib import Path
from retention.run import batches, tests, passes
from semantic import study
from roles.run import cases, TEST

VALID = "Birgit Roar Elin Tor Aud Leif Bente Nora Iben Mats".split()
FINAL = [("belønnet","belønnet"),("fotograferte","fotografert"),("klemte","klemt"),("passerte","passert")]


def validation():
    names = dict(zip("Hedda Bjørn Selim Pia Trine Åse Rune Magne Lise Odd".split(),VALID))
    def rename(t):
        return re.sub(r"\b\w+\b",lambda m:names.get(m[0],m[0]),t)
    return [[(rename(t),y) for t,y in bank] for bank in tests()[:3]] + [[
        (t,y) for verb in [("roste","rost"),("beskyttet","beskyttet")]
        for a,b in zip(VALID[::2],VALID[1::2]) for _,t,y in cases(a,b,verb)]]


def final():
    return tests()[:3]+[[(t,y) for verb in FINAL for a,b in zip(TEST[::2],TEST[1::2])
                        for _,t,y in cases(a,b,verb)]]


def safe(base,row):
    return all(x>=y-8 for x,y in zip(row[:3],base[:3]))


def select(trace):
    return max((i for i in trace if safe(trace[0],trace[i])),
               key=lambda i:(trace[i][3],sum(trace[i][:3]),-i))


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok = study.load(seed)
    initial = torch.load("old/varied.pt",weights_only=True)
    cache = {}
    def enc(t):
        if t not in cache:
            cache[t]=study.encode(tok,t)
        return cache[t]

    @torch.no_grad()
    def assess(banks):
        model.eval()
        result=[]
        for bank in banks:
            rows=[enc(t) for t,y in bank]
            out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(out).all()
            result.append(sum(int(r[y]>r[1-y]) for r,(_,y) in zip(out,bank)))
        model.train()
        return result

    val=validation()
    model.load_state_dict(initial)
    start=assess(val)
    report={}
    for mix in (False,True):
        tag="mix" if mix else "pure"
        model.load_state_dict(initial)
        torch.manual_seed(seed)
        opt=torch.optim.AdamW(model.parameters(),lr=0.0001)
        trace={0:start}
        torch.save(model.state_dict(),tag+".pt")
        for i,rows in enumerate(batches(seed,True),1):
            batch=rows if mix else rows[:8]
            pred=study.scores(model,[enc(t) for t,y in batch])
            loss=torch.nn.functional.cross_entropy(pred,torch.tensor([y for _,y in batch]))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            if i%50==0:
                trace[i]=assess(val)
                if select(trace)==i:
                    torch.save(model.state_dict(),tag+".pt")
        torch.save(model.state_dict(),tag+"-end.pt")
        report[tag]=dict(trace=trace,chosen=select(trace),
                         warning=next((i for i in trace if not safe(start,trace[i])),None),
                         sha=study.checksum(Path(tag+".pt")))
    bank=final()
    model.load_state_dict(initial)
    base=assess(bank)
    print("MICRO",seed,"base",*base)
    for tag,r in report.items():
        for suffix in ("-end",""):
            model.load_state_dict(torch.load(tag+suffix+".pt",weights_only=True))
            if not suffix:
                assert assess(val)==r["trace"][r["chosen"]]
            score=assess(bank)
            r["end" if suffix else "selected"]=score
            print("MICRO",seed,tag+suffix,200 if suffix else r["chosen"],r["warning"],*score,passes(base,score))
    Path("selection.json").write_text(json.dumps(dict(seed=seed,base=base,arms=report)))


if __name__=="__main__":
    main(int(sys.argv[1]))
