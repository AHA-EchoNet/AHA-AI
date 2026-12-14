"""Shared word-to-candidate matcher with an explicit ordering rule."""
import json,sys
from names.run import TRAIN,TEST
from semantic import study


def examples(train):
    pool=TRAIN if train else TEST
    for i,a in enumerate(pool):
        b,c,d=[pool[(i+j)%len(pool)] for j in (5,11,17)]
        verbs=("hjalp","fulgte","stoppet","besøkte") if train else ("filmet","så","tegnet","fotograferte")
        for v in verbs:
            for x,y in ((a,b),(b,a)):
                if train:
                    yield "train",f"{x} {v} {y} hjemme",(a,b),x,d
                    yield "train",f"hjemme {v} {x} {y}",(a,b),x,d
                else:
                    for tag,p in (("two",f"i går {v} {x} {y}"),
                                  ("front",f"mens {c} ventet {v} {x} {y}"),
                                  ("inside",f"{x} og {c} {v} {y}"),
                                  ("end",f"{x} {v} {y} og {c}")):
                        yield tag,p,(a,b),x,d


def counts(rows):
    return [sum(rows),sum(a and b for a,b in zip(rows[::2],rows[1::2]))]


def main(seed):
    import torch
    from torch.nn.functional import normalize
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,PAD
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    torch.manual_seed(seed)
    random=type(model)(**model.config)
    train,test=list(examples(True)),list(examples(False))
    data=train+test
    report={}

    @torch.no_grad()
    def run(net,tag):
        net.eval()
        def embed(w):
            return net.token(torch.tensor(tok.encode(" "+w))).mean(0)
        words=set(TRAIN+TEST)
        candidates={w:embed(w) for w in words}
        states=[]
        for i in range(0,len(data),32):
            parts=[[tok.encode(" "+w) for w in p.split()] for _,p,*_ in data[i:i+32]]
            seq=[torch.tensor([BOS]+sum(row,[])) for row in parts]
            h=net.features(torch.nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD))
            for v,s,row in zip(h,seq,parts):
                states.append(torch.stack([u.mean(0) for u in v[1:len(s)].split(list(map(len,row)))]))
        for mode in ("context","isolated"):
            def features(i,name):
                h=states[i] if mode=="context" else torch.stack([embed(w) for w in data[i][1].split()])
                return (normalize(h)*normalize(candidates[name],dim=0)).double()
            xs=[]; ys=[]
            for i,(_,p,opts,_,_) in enumerate(train):
                for name in opts:
                    xs.append(features(i,name))
                    ys.extend(int(w==name) for w in p.split())
            x=torch.cat(xs)
            weights=torch.linalg.solve(x.T@x+0.01*torch.eye(x.size(1)),x.T@torch.tensor(ys,dtype=torch.double))
            bins={}
            for i,(kind,p,opts,first,absent) in enumerate(test,len(train)):
                scores=[features(i,w)@weights for w in (*opts,absent)]
                assert all(torch.isfinite(s).all() for s in scores)
                loc=[int(s.argmax()) for s in scores[:2]]
                target=[p.split().index(w) for w in opts]
                right=(loc[0]-loc[1])*(target[0]-target[1])>0
                bucket=bins.setdefault(kind,[[],[],[]])
                bucket[0].append(right)
                bucket[1].append(loc==target)
                bucket[2].append(bool(scores[0].max()>scores[2].max()))
            for kind,(order,exact,present) in bins.items():
                key=f"{tag}-{mode}-{kind}"
                report[key]=counts(order)+[sum(exact),sum(present)]
                print("MICRO",seed,key,*report[key])
    for kind in ("two","front","inside","end"):
        subset=[r for r in test if r[0]==kind]
        hits=[min(o,key=p.split().index)==f for _,p,o,f,_ in subset]
        report["literal-"+kind]=counts(hits)
        assert report["literal-"+kind]==[256,128]
    run(model,"trained")
    run(random,"random")
    with open("pointer.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
