"""Continue 1.5 from identical weights under two fixed objectives."""
import json,sys,hashlib
from pathlib import Path
from micro5.corpus import audit,training,tests,prose,TOPICS,pairs,expand,schedule,study


def banks():
    return tests()+[[item for row in pairs(True) if row[0]==topic for item in expand(row)]
                    for topic in TOPICS]+[[item for pair in prose() for item in pair]]


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    from aha_tokenizer import BOS,EOS,PAD
    state=torch.load("old/varied.pt",weights_only=True)
    source=study.checksum(Path("old/varied.pt"))
    cache={}
    def enc(t):
        if t not in cache:
            cache[t]=study.encode(tok,t)
            assert max(len(s)-1 for s,_ in cache[t])<=model.config["block"],t
        return cache[t]

    def sequence_loss(texts):
        seq=[torch.tensor([BOS]+tok.encode(t)+[EOS]) for t in texts]
        x=torch.nn.utils.rnn.pad_sequence(seq,batch_first=True,padding_value=PAD)
        out=model(x[:,:-1])
        return torch.nn.functional.cross_entropy(out.flatten(0,1),x[:,1:].flatten(),ignore_index=PAD)

    samples=list(schedule(seed))
    data=banks()
    corpus=audit()
    for bank in data+samples:
        for t,y in bank:
            enc(t)
    report=dict(seed=seed,source=source,examples=corpus,steps=len(samples),
                digest=hashlib.sha256(json.dumps(samples).encode()).hexdigest())
    stories=[p[0][0].rsplit(". ",1)[0]+"." for p in prose()]

    @torch.no_grad()
    def evaluate(tag):
        model.eval()
        hits=[]
        for bank in data:
            rows=[enc(t) for t,y in bank]
            z=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(z).all()
            hits.append([int(r[y]>r[1-y]) for r,(_,y) in zip(z,bank)])
        nll=sequence_loss(stories).item()
        assert nll<1e6
        both=[sum(a*b for a,b in zip(h[::2],h[1::2])) for h in hits[4:]]
        report[tag]=dict(hits=hits,nll=nll)
        print("MICRO",seed,tag,*map(sum,hits),*both,round(nll,5),flush=True)

    model.load_state_dict(state)
    evaluate("base")
    prior=json.loads(Path("old/transfer.json").read_text())["varied"]
    assert report["base"]["hits"][:3]==[prior[k] for k in ("time","negative","group")]
    for tag,weight in (("qa",0.),("joint",0.2)):
        model.load_state_dict(state)
        model.train()
        torch.manual_seed(seed)
        opt=torch.optim.AdamW(model.parameters(),lr=0.0001)
        trace=[]
        for i,batch in enumerate(samples):
            opt.zero_grad()
            z=study.scores(model,[enc(t) for t,y in batch])
            loss=torch.nn.functional.cross_entropy(z,torch.tensor([y for t,y in batch]))
            loss.backward()
            if weight:
                lm=sequence_loss([t.split(". ",1)[0]+"." for t,y in batch[:16]])
                (weight*lm).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            trace.append([loss.item(),lm.item() if weight else None])
        path=Path(tag+".pt")
        torch.save(model.state_dict(),path)
        model.load_state_dict(torch.load(path,weights_only=True))
        change=sum(float((p.detach()-state[n]).square().sum()) for n,p in model.named_parameters())
        assert 0<change<float("inf")
        evaluate(tag)
        report[tag].update(sha256=study.checksum(path),change=change,loss=trace)
    Path("micro5.json").write_text(json.dumps(report))
    Path("config.json").write_text(json.dumps(model.config))


if __name__=="__main__":
    main(int(sys.argv[1]))
