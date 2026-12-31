"""Matched readouts of fixed and varied name positions."""
import json,sys
from layers.run import training,novel,probes,split,study


from boundaries.run import chunks


def place(row,pattern):
    k,t,p,q,o,y=row
    a,v,b=p.rstrip(".").split()
    sentences=[f"{a} {v} {b} svært ofte",f"svært ofte {v} {a} {b}",
               f"{a} {v} ofte {b} hjemme",f"hjemme {v} {a} ofte {b}"]
    return k,t,sentences[pattern],q,o,y


def train_rows(mix):
    counters={}
    for row in training():
        t=row[1]
        if t=="middle":
            continue
        i=counters.get(t,0)
        counters[t]=i+1
        yield place(row,((i//2)+(i//8))%2 if mix else 0)


def position(r,relative):
    _,t,p,_,opts,_=r
    words=p.split()
    if t=="present":
        return next(i for i,w in enumerate(opts) if w in words)
    if relative:
        return int((words.index(opts[0])>words.index(opts[1]))==(t=="first"))
    w=words[0 if t=="first" else 2]
    return opts.index(w) if w in opts else 0


def main(seed):
    import torch
    from torch.nn.functional import normalize
    torch.set_num_threads(2)
    trained,tok=study.load(seed)
    from aha_tokenizer import BOS,PAD
    trained.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    torch.manual_seed(seed)
    random=type(trained)(**trained.config)
    table=torch.randn(trained.token.weight.shape,generator=torch.Generator().manual_seed(2026))
    def word(w):
        return table[tok.encode(" "+w)].mean(0)
    old=list(probes(split(lambda n:len(tok.encode(" "+n)))))
    new=list(map(novel,old))
    sets=[[place(r,f) for r in rows if r[1]!="middle"] for f in range(4) for rows in (old,new)]
    banks=[list(train_rows(mix))+sum(sets,[]) for mix in (False,True)]
    data=banks[0]+banks[1]
    texts=list(dict.fromkeys(r[2] for r in data))
    ids={t:i for i,t in enumerate(texts)}
    report={}

    @torch.no_grad()
    def run(model,tag):
        model.eval()
        values=[]
        prefix=[BOS]+tok.encode("Spørsmål:")
        for i in range(0,len(texts),32):
            parts=[chunks(tok,p) for p in texts[i:i+32]]
            seq=[prefix+sum(row,[]) for row in parts]
            x=torch.nn.utils.rnn.pad_sequence([torch.tensor(s) for s in seq],batch_first=True,padding_value=PAD)
            for h,s,spans in zip(model.features(x),seq,parts):
                h=h[len(prefix):len(s)]
                values.append(torch.cat([v.mean(0) for v in h.split([len(w) for w in spans])]))
        for mode,bank in zip(("fixed","mixed"),banks):
            for t in ("first","last","present"):
                items=[r for r in bank if r[1]==t]
                n=256
                assert len(items)==n+8*192
                d=normalize(torch.stack([word(r[4][0])-word(r[4][1]) for r in items]).double())
                y=torch.tensor([1-2*r[-1] for r in items],dtype=torch.double)
                h=torch.stack([values[ids[r[2]]] for r in items]).double()
                h=normalize(h-h[:n].mean(0))
                kernel=(h@h[:n].T)*(d@d[:n].T)
                alpha=torch.linalg.solve(kernel[:n]+0.1*torch.eye(n),y[:n])
                margins=(kernel[n:]@alpha)*y[n:]
                assert torch.isfinite(margins).all()
                for name,m in enumerate(margins.chunk(8)):
                    hits=m>0
                    report.setdefault(f"{tag}-{mode}-{name}",{})[t]=[int(hits.sum()),int(hits.reshape(-1,2).all(1).sum())]
    run(trained,"trained")
    run(random,"random")
    for i,bank in enumerate(sets):
        for flag in (False,True):
            parts={}
            for t in ("first","last","present"):
                hits=[position(r,flag)==r[-1] for r in bank if r[1]==t]
                parts[t]=[sum(hits),sum(a and b for a,b in zip(hits[::2],hits[1::2]))]
            report[f"rule-{int(flag)}-{i}"]=parts
    for key,parts in report.items():
        print("MICRO",seed,key,*parts["first"],*parts["last"],*parts["present"])
    with open("relative.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
