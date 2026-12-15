"""Matched seven-word clauses. Read out voice with the 3.1 training protocol."""
import json,sys
from bridge.run import rows, TEST, study

FORMS=[("reddet","redde","reddet","reddes"),("vekket","vekke","vekket","vekkes"),
       ("inviterte","invitere","invitert","inviteres"),("belønnet","belønne","belønnet","belønnes")]


def exam():
    for i,a in enumerate(TEST):
        b,c=TEST[(i+7)%len(TEST)],TEST[(i+13)%len(TEST)]
        for past,inf,part,sform in FORMS:
            for source in (False,True):
                for x,y in ((a,b),(b,a)):
                    patterns=[
                        f"{x} {past} {y} tidlig på dagen hjemme",
                        f"{x} ble glad og {past} {y} hjemme",
                        f"{x} {past} {y} av egen fri vilje",
                        f"{x} ble glad av å {inf} {y}",
                        f"{y} ble {part} av {x} i går",
                        f"{y} blir {part} av {x} hver dag",
                        f"{y} {sform} av {x} hver eneste dag",
                        f"{y} er blitt {part} av {x} tidligere"]
                    for k,p in enumerate(patterns):
                        yield k,source,(p+(" ifølge "+c if source else "")).split(),(a,b),x


def marker(words):
    return "ble" in words and "av" in words


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,PAD
    model.load_state_dict(torch.load("old/varied.pt",weights_only=True))
    torch.manual_seed(seed)
    control=type(model)(**model.config)
    tr=list(rows(True))
    te=list(exam())
    data=[r[0] for r in tr]+[r[2] for r in te]
    report={}

    @torch.no_grad()
    def run(net,tag):
        net.eval()
        features=[]
        for start in range(0,len(data),32):
            parts=[[tok.encode(" "+w) for w in words] for words in data[start:start+32]]
            seq=[torch.tensor([BOS]+sum(row,[])) for row in parts]
            h=net.features(torch.nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD))
            for v,s,spans in zip(h,seq,parts):
                states=torch.stack([u.mean(0) for u in v[1:len(s)].split(list(map(len,spans)))])
                features.append(torch.nn.functional.normalize(states.double()).mean(0))
        x=torch.stack(features[:len(tr)])
        y=torch.tensor([1. if r[-1] else -1. for r in tr],dtype=torch.double)
        weights=torch.linalg.solve(x.T@x+0.1*torch.eye(x.size(1)),x.T@y)
        pred=torch.stack(features[len(tr):])@weights
        assert torch.isfinite(pred).all()
        for j,(k,src,words,opts,actor) in enumerate(te):
            ordered=sorted(opts,key=words.index)
            for name,passive in [(tag,bool(pred[j]>0)),("marker",marker(words))]:
                if tag=="random" and name=="marker":
                    continue
                key=f"{name}-{int(src)}-{k}"
                report.setdefault(key,[]).append(ordered[int(passive)]==actor)

    run(model,"micro")
    run(control,"random")
    for name in ("micro","random","marker"):
        for s in (0,1):
            parts=[report[f"{name}-{s}-{k}"] for k in range(8)]
            print("MICRO",seed,name+str(s),*map(sum,parts),
                  sum(a and b for part in parts for a,b in zip(part[::2],part[1::2])))
    with open("voice.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
