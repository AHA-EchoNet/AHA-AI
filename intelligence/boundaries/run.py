"""Matched readouts of four equal token spans versus four actual words."""
import json,sys
from layers.run import training,novel,probes,split,study


def arrange(row,front=False):
    k,t,p,q,o,y=row
    a,v,b=p.rstrip(".").split()
    text=f"hjemme {v} {a} {b}" if front else f"{a} {v} {b} hjemme"
    return k,t,text,q,o,y


def chunks(tok,text):
    return [tok.encode(" "+w) for w in text.split()]


def task(row):
    k,t,p,q,o,y=row
    return k,t,p,"Hvilket verb står i setningen?" if t=="middle" else q,o,y


def bag(row):
    words=set(row[2].rstrip(".").split())
    present=[w in words for w in row[4]]
    return present.index(True) if sum(present)==1 else 0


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
    sets=[[arrange(r,f) for r in rows] for f in (False,True) for rows in (old,new)]
    for a,b in zip(sets[0]+sets[1],sets[2]+sets[3]):
        assert sorted(chunks(tok,a[2]))==sorted(chunks(tok,b[2]))
    data=list(map(task,list(map(arrange,training()))+sum(sets,[])))
    texts=list(dict.fromkeys(r[2] for r in data))
    ids={t:i for i,t in enumerate(texts)}
    report={}

    @torch.no_grad()
    def run(model,tag):
        model.eval()
        states={k:[] for k in ("quarters","words")}
        prefix=[BOS]+tok.encode("Spørsmål:")
        for i in range(0,len(texts),32):
            parts=[chunks(tok,p) for p in texts[i:i+32]]
            seq=[prefix+sum(row,[]) for row in parts]
            x=torch.nn.utils.rnn.pad_sequence([torch.tensor(s) for s in seq],batch_first=True,padding_value=PAD)
            for h,s,spans in zip(model.features(x),seq,parts):
                h=h[len(prefix):len(s)]
                groups={"quarters":h.tensor_split(4),"words":h.split([len(v) for v in spans])}
                for mode,segments in groups.items():
                    states[mode].append(torch.cat([v.mean(0) for v in segments]))
                assert states["quarters"][-1].shape==states["words"][-1].shape
        for t in ("first","last","present","middle"):
            items=[r for r in data if r[1]==t]
            n=256
            assert len(items)==n+4*192
            d=normalize(torch.stack([word(r[4][0])-word(r[4][1]) for r in items]).double())
            y=torch.tensor([1-2*r[-1] for r in items],dtype=torch.double)
            for mode,values in states.items():
                h=torch.stack([values[ids[r[2]]] for r in items]).double()
                h=normalize(h-h[:n].mean(0))
                kernel=(h@h[:n].T)*(d@d[:n].T)
                alpha=torch.linalg.solve(kernel[:n]+0.1*torch.eye(n),y[:n])
                margins=(kernel[n:]@alpha)*y[n:]
                assert torch.isfinite(margins).all()
                for name,m in zip(("old","new","shift","both"),margins.chunk(4)):
                    hits=m>0
                    report.setdefault(f"{tag}-{mode}-{name}",{})[t]=[int(hits.sum()),int(hits.reshape(-1,2).all(1).sum())]
    run(trained,"trained")
    run(random,"random")
    for key,parts in report.items():
        print("MICRO",seed,key,*[sum(v) for v in zip(*parts.values())],*[x[0] for x in parts.values()])
    for bank in sets:
        hits=[bag(r)==r[-1] for r in bank]
        assert sum(hits)==576 and sum(a and b for a,b in zip(hits[::2],hits[1::2]))==192
    with open("boundaries.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
