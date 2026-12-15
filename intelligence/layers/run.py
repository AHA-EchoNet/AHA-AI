"""Frozen layer probes, independent common answer vectors."""
import sys,json
from readout.run import training,rule
from reading.run import probes,split,VERBS
from semantic import study

WORDS=dict(zip(VERBS,("malte","fotograferte","tegnet","intervjuet")))


def novel(row):
    k,t,p,q,opts,y=row
    a,v,b=p.split()
    return k,t,f"{a} {WORDS[v]} {b}",q,tuple(WORDS.get(w,w) for w in opts),y


def prompt(row,mode):
    _,_,p,q,_,_=row
    return "Spørsmål: "+{"sentence":p,"full":p+" "+q+"\nSvar:","empty":q+"\nSvar:"}[mode]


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
    train=training()
    old=list(probes(split(lambda n:len(tok.encode(" "+n)))))
    new=list(map(novel,old))
    assert all(rule(r)==r[-1] for r in new)
    report={}

    @torch.no_grad()
    def extract(model,texts):
        model.eval()
        result=[]
        for i in range(0,len(texts),32):
            seq=[[BOS]+tok.encode(t) for t in texts[i:i+32]]
            tokens=torch.nn.utils.rnn.pad_sequence([torch.tensor(s) for s in seq],batch_first=True,padding_value=PAD)
            idx=(torch.arange(len(seq)),torch.tensor([len(s)-1 for s in seq]))
            layers=[]
            def capture(module,args,out):
                layers.append(out[idx])
            handles=[layer.register_forward_hook(capture) for layer in model.stack.layers]
            try:
                final=model.features(tokens)[idx]
            finally:
                for handle in handles:
                    handle.remove()
            assert len(layers)==len(model.stack.layers)
            result.append(torch.stack(layers+[final]))
        return torch.cat(result,dim=1).double()

    for tag,model in (("trained",trained),("random",random)):
        for mode in ("sentence","full","empty"):
            data=train+old+new
            texts=list(dict.fromkeys(prompt(r,mode) for r in data))
            ids={t:i for i,t in enumerate(texts)}
            features=extract(model,texts)
            for task in ("first","last","present","middle"):
                items=[r for r in data if r[1]==task]
                n=256
                assert len(items)==n+384
                d=normalize(torch.stack([word(r[4][0])-word(r[4][1]) for r in items]).double())
                y=torch.tensor([1-2*r[-1] for r in items],dtype=torch.double)
                for level,layer in enumerate(features,1):
                    h=layer[[ids[prompt(r,mode)] for r in items]]
                    h=normalize(h-h[:n].mean(0))
                    kernel=(h@h[:n].T)*(d@d[:n].T)
                    alpha=torch.linalg.solve(kernel[:n]+0.1*torch.eye(n),y[:n])
                    margin=kernel[n:]@alpha
                    assert torch.isfinite(margin).all()
                    if mode=="empty":
                        assert torch.allclose(margin[::2],margin[1::2])
                    for name,values in zip(("old","new"),(margin*y[n:]).chunk(2)):
                        hits=values>0
                        key=f"{tag}-{mode}-{level}-{name}"
                        report.setdefault(key,{})[task]=[int(hits.sum()),int(hits.reshape(-1,2).all(1).sum()),int((values==0).sum())]
    for key,parts in report.items():
        print("MICRO",seed,key,*[sum(v) for v in zip(*parts.values())],parts["middle"][0])
    with open("layers.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
