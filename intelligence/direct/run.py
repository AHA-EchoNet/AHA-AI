"""Frozen 1.5. Each adjacent pair reverses the agents, keeping the query."""
import json,sys
from semantic import study
from grammar.run import NEW
from roles.run import TEST


def pairs():
    for v,(past,part) in enumerate(NEW):
        for i,(a,b) in enumerate(zip(TEST[::2],TEST[1::2])):
            names=(a,b) if (i+v)%2==0 else (b,a)
            for passive in (False,True):
                for target in (False,True):
                    query=f"Hvem ble {part}?" if target else f"Hvem {past} den andre?"
                    for x,y in ((a,b),(b,a)):
                        p=f"{y} ble {part} av {x}." if passive else f"{x} {past} {y}."
                        binary=[f"Ble {n} {part}?" if target else f"Var det {n} som {past}?" for n in names]
                        yield p,query,names,binary,names.index(y if target else x)


def summary(values):
    return [sum(values),len(values),sum(x and y for x,y in zip(values[::2],values[1::2]))]


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,EOS
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    model.eval()
    requests={}
    def add(text,options):
        prefix=[BOS]+tok.encode("Spørsmål: "+text+"\nSvar:")
        requests[text,options]=[(prefix+tok.encode(" "+o)+[EOS],len(prefix)) for o in options]

    data=list(pairs())
    yn=("Ja","Nei")
    for p,q,n,b,_ in data:
        add(p+" "+q,n)
        add(q,n)
        for t in b:
            add(p+" "+t,yn)
    rows=list(requests.values())
    with torch.no_grad():
        out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
    assert torch.isfinite(out).all()
    scores=dict(zip(requests,(out[:,0]-out[:,1]).tolist()))
    report={k:[] for k in ("direct","adjusted","binary0","binary1","both","same","margins")}
    for p,q,n,b,gold in data:
        d=scores[p+" "+q,n]
        prior=scores[q,n]
        sign=1-2*gold
        report["direct"].append(d*sign>0)
        report["adjusted"].append((d-prior)*sign>0)
        report["same"].append(d*prior>0)
        values=[scores[p+" "+t,yn] for t in b]
        report["margins"].append([d,prior,*values])
        for j,val in enumerate(values):
            report["binary"+str(j)].append(val*(1 if j==gold else -1)>0)
        report["both"].append(report["binary0"][-1] and report["binary1"][-1])
    binary=report["binary0"]+report["binary1"]
    print("MICRO",seed,*summary(binary),*summary(report["direct"]),*summary(report["adjusted"]),
          sum(report["same"]),sum(report["both"]),sum(report["direct"][::4])+sum(report["direct"][1::4]))
    with open("direct.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
