"""Bilinear ridge readout, fixed regularization, one head per supplied task."""
import json,sys
from reading.run import probes,split
from names.run import TRAIN
from semantic import study


def training():
    return list(probes([list(zip(TRAIN[::2],TRAIN[1::2])),
                        list(zip(TRAIN[::2],TRAIN[3::2]+TRAIN[1:2]))]))


def rule(row):
    _,task,p,_,opts,_ = row
    words=p.rstrip(".").split()
    if task=="present":
        return next(i for i,w in enumerate(opts) if w in words)
    return opts.index(words[{"first":0,"middle":1,"last":2}[task]])


def main(seed):
    import torch
    from torch.nn.functional import normalize
    torch.set_num_threads(2)
    trained,tok=study.load(seed)
    from aha_tokenizer import BOS,EOS,PAD
    trained.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    torch.manual_seed(seed)
    random_model=type(trained)(**trained.config)
    train=training()
    test=list(probes(split(lambda n:len(tok.encode(" "+n)))))
    report={}

    @torch.no_grad()
    def run(model,tag):
        model.eval()
        def inputs(row):
            _,_,p,q,opts,_=row
            prefix=[BOS]+tok.encode("Spørsmål: "+p+" "+q+"\nSvar:")
            return [(prefix+tok.encode(" "+o)+[EOS],len(prefix)) for o in opts]
        rows=[inputs(r) for r in test]
        out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
        raw=out[:,0]-out[:,1]
        for task in ("first","last","present","middle"):
            tr=[r for r in train if r[1]==task]
            idx=[i for i,r in enumerate(test) if r[1]==task]
            te=[test[i] for i in idx]
            data=tr+te
            n=len(tr)
            prompts=[x[0][0][:x[0][1]] for x in map(inputs,data)]
            vectors=[]
            for i in range(0,len(data),32):
                batch=prompts[i:i+32]
                tokens=torch.nn.utils.rnn.pad_sequence([torch.tensor(x) for x in batch],batch_first=True,padding_value=PAD)
                h=model.features(tokens)
                vectors.append(h[range(len(batch)),[len(x)-1 for x in batch]])
            h=torch.cat(vectors).double()
            h=normalize(h-h[:n].mean(0))
            def word(w):
                return model.token(torch.tensor(tok.encode(" "+w))).mean(0)
            d=normalize(torch.stack([word(r[4][0])-word(r[4][1]) for r in data]).double())
            kernel=(h@h[:n].T)*(d@d[:n].T)
            labels=torch.tensor([1-2*r[-1] for r in tr],dtype=torch.double)
            alpha=torch.linalg.solve(kernel[:n]+0.1*torch.eye(n),labels)
            pred=kernel[n:]@alpha
            gold=torch.tensor([1-2*r[-1] for r in te])
            for method,margin in (("raw",raw[idx]),("probe",pred)):
                assert torch.isfinite(margin).all()
                hits=margin*gold>0
                key=tag+"-"+method+"-"+task
                report[key]=[int(hits.sum()),int(hits.reshape(-1,2).all(1).sum())]
                print("MICRO",seed,key,*report[key])
    assert len(test)==768 and all(rule(r)==r[-1] for r in test)
    run(trained,"trained")
    run(random_model,"random")
    with open("readout.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
