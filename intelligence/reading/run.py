"""Forced-choice reading probes with frozen weights."""
import sys,json
from names.run import split,TEST
from semantic import study

VERBS=("hjalp","fulgte","stoppet","besøkte")


def probes(groups):
    for kind,pairs in zip(("equal","mixed"),groups):
        for i,(a,b) in enumerate(pairs):
            c=pairs[(i+1)%len(pairs)][0]
            for j,v in enumerate(VERBS):
                names=(a,b) if (i+j)%2==0 else (b,a)
                for task,question in [("first","Hvilket navn står først?"),
                                      ("last","Hvilket navn står sist?"),
                                      ("present","Hvilket navn er nevnt?")]:
                    for x,y in ((a,b),(b,a)):
                        text=f"{x} {v} {y}."
                        if task=="present":
                            text=f"{x} {v} {c}." if j%2 else f"{c} {v} {x}."
                        yield kind,task,text,question,names,names.index(y if task=="last" else x)
            for options in (VERBS[:2],VERBS[2:]):
                for x,y in ((a,b),(b,a)):
                    for g,v in enumerate(options):
                        yield kind,"middle",f"{x} {v} {y}.","Hvilket ord står mellom navnene?",options,g


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,EOS
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    model.eval()
    groups=split(lambda n:len(tok.encode(" "+n)))
    data=list(probes(groups))
    requests={}
    for _,_,p,q,opts,_ in data:
        for text in (q,p+" "+q):
            prefix=[BOS]+tok.encode("Spørsmål: "+text+"\nSvar:")
            requests[text,opts]=[(prefix+tok.encode(" "+o)+[EOS],len(prefix)) for o in opts]
    rows=list(requests.values())
    with torch.no_grad():
        out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
    assert torch.isfinite(out).all()
    scores=dict(zip(requests,(out[:,0]-out[:,1]).tolist()))
    report={}
    for kind,task,p,q,opts,g in data:
        d=scores[p+" "+q,opts]
        prior=scores[q,opts]
        report.setdefault(kind+"-"+task,[]).append([d,prior,g])
    for key,items in report.items():
        hits=[d*(1-2*g)>0 for d,_,g in items]
        print("MICRO",seed,key,len(hits),sum(hits),sum(x and y for x,y in zip(hits[::2],hits[1::2])),
              sum(d*p>0 for d,p,_ in items))
    with open("reading.json","w") as f:
        json.dump(dict(groups=groups,report=report),f)


if __name__=="__main__":
    main(int(sys.argv[1]))
