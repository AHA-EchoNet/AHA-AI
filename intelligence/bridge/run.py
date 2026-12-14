"""Separate word alignment from a learned active/passive decision."""
import sys,json
from names.run import TRAIN,TEST
from roles.run import VERBS,UNSEEN
from semantic import study


def rows(train):
    pool=TRAIN if train else TEST
    for i,a in enumerate(pool):
        b,c=pool[(i+7)%len(pool)],pool[(i+13)%len(pool)]
        for v,p in (VERBS[:4] if train else UNSEEN):
            for prefix in ([""] if train else ["",f"ifølge {c} "]):
                for x,y in ((a,b),(b,a)):
                    for passive in (False,True):
                        text=f"{y} ble {p} av {x}" if passive else f"{x} {v} {y}"
                        if prefix:
                            text=f"{prefix}ble {y} {p} av {x}" if passive else f"{prefix}{v} {x} {y}"
                        yield text.split(),(a,b),x,passive


def main(seed):
    import torch
    from torch.nn.functional import normalize
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,PAD
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    torch.manual_seed(seed)
    control=type(model)(**model.config)
    tr,te=list(rows(True)),list(rows(False))
    data=tr+te
    report={}

    @torch.no_grad()
    def run(net,tag):
        net.eval()
        states=[]
        embeddings=[]
        for start in range(0,len(data),32):
            parts=[[tok.encode(" "+w) for w in words] for words,*_ in data[start:start+32]]
            seq=[torch.tensor([BOS]+sum(parts_i,[])) for parts_i in parts]
            h=net.features(torch.nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD))
            for v,s,spans in zip(h,seq,parts):
                states.append(normalize(torch.stack([u.mean(0) for u in v[1:len(s)].split(list(map(len,spans)))]).double()))
                embeddings.append(normalize(torch.stack([net.token(torch.tensor(z)).mean(0) for z in spans]).double()))

        def ridge(x,y):
            return torch.linalg.solve(x.T@x+0.1*torch.eye(x.size(1)),x.T@y)
        n=len(tr)
        x,y=torch.cat(states[:n]),torch.cat(embeddings[:n])
        projection=ridge(x,y)
        features=torch.stack([s.mean(0) for s in states])
        voice=ridge(features[:n],torch.tensor([1. if r[-1] else -1. for r in tr],dtype=torch.double))
        assert torch.isfinite(projection).all() and torch.isfinite(voice).all()
        bins={}
        for i,(words,opts,actor,passive) in enumerate(te,n):
            truth=[words.index(w) for w in opts]
            candidates=normalize(torch.stack([net.token(torch.tensor(tok.encode(" "+w))).mean(0) for w in opts]).double())
            predicted=bool(features[i]@voice>0)
            for method,z in [("raw",states[i]),("project",normalize(states[i]@projection)),("isolated",embeddings[i])]:
                loc=(candidates@z.T).argmax(1).tolist()
                correct=loc[0]!=loc[1] and opts[int((loc[0]>loc[1])!=predicted)]==actor
                k=f"{tag}-{method}-{3 if words[0]=='ifølge' else 2}-{int(passive)}"
                bins.setdefault(k,[]).append((loc==truth,predicted==passive,correct))
        for key,items in bins.items():
            exact,oracle,actor=zip(*items)
            report[key]=[len(items),sum(exact),sum(oracle),sum(actor),
                         sum(a and b for a,b in zip(actor[::2],actor[1::2]))]
            print("MICRO",seed,key,*report[key])
    run(model,"micro")
    run(control,"random")
    with open("bridge.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
