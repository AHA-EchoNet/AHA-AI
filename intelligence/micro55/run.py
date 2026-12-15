"""Replay saved AdamW state and reduce rate after confirmed rollback."""
from micro54.run import final,audit,banks,reading,study,batches,monitors,contrast
import sys,json
from pathlib import Path


def unseen():
    names="Signe Erlend Tora Knut Randi Jo Rune Mari".split()
    for i,a in enumerate(names):
        b=names[(i+3)%8]
        for v,day in zip(("svømte","danset","syklet","løp"),("lørdag","søndag","onsdag","mandag")):
            for k in (0,1):
                x,y=(b,a) if k else (a,b)
                neg=" ikke" if k else ""
                yield [(f"På {day} {v} {a}{neg}. Er det riktig at {a} {v}?",k),
                       (f"{a} var med på laget. {'Ingen' if k else 'Alle'} på laget {v}. {v.capitalize()} {a}?",k),
                       (f"{y} dro hjem etter {x} på {day}. Dro {a} hjem først?",k),
                       (f"På {day} tok {x} et bilde av {y}. Var {a} bak kameraet?",k)]


def verify(seed):
    audit(seed)
    used={s for b in list(batches(seed,"mix"))+banks()+[list(reading()),list(contrast())]+monitors()+list(zip(*final())) for s,y in b}
    for bank in zip(*unseen()):
        texts={s for s,y in bank}
        assert len(texts)==64 and not texts&used
        assert [y for s,y in bank]==[0,1]*32
        used.update(texts)


def equal(a,b):
    import torch
    if isinstance(a,torch.Tensor):
        return torch.equal(a,b)
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,(list,tuple)):
        return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b


def main(seed):
    import torch
    verify(seed)
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    path=Path("previous/old/varied.pt")
    meta=json.loads(Path("previous/micro5.json").read_text())
    assert study.checksum(path)==meta["source"]
    state=torch.load(path,weights_only=True)
    cache={}
    def enc(s):
        if s not in cache:
            cache[s]=study.encode(tok,s)
        return cache[s]

    @torch.no_grad()
    def assess(data):
        model.eval()
        hits=[]
        for bank in data:
            rows=[enc(s) for s,y in bank]
            out=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(out).all()
            hits.append([int(r[y]>r[1-y]) for r,(_,y) in zip(out,bank)])
        return hits
    from copy import deepcopy
    root=Path("saved")
    prior=json.loads((root/"report.json").read_text())
    report={}
    samples=list(batches(seed,"mix"))

    def update(batch):
        model.train()
        opt.zero_grad()
        loss=torch.nn.functional.cross_entropy(study.scores(model,[enc(s) for s,y in batch]),torch.tensor([y for s,y in batch]))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
        opt.step()

    for tag,rate in (("high",1e-4),("low",3e-5)):
        if not prior[tag]["trigger"]:
            report[tag]=dict(trigger=False)
            continue
        path=root/(tag+".pt")
        assert study.checksum(path)==prior[tag]["sha"]
        snap=torch.load(path,weights_only=True)
        n=snap["step"]
        assert seed==snap["seed"] and n==prior[tag]["safe"]<192
        torch.manual_seed(seed)
        model.load_state_dict(state)
        opt=torch.optim.AdamW(model.parameters(),lr=rate)
        for batch in samples[:n]:
            update(batch)
        local=dict(model=model.state_dict(),optimizer=opt.state_dict(),rng=torch.get_rng_state())
        cross=[equal(local[k],snap[k]) for k in local]
        torch.save(local,"local.tmp")
        update(samples[n])
        control=deepcopy((model.state_dict(),opt.state_dict(),torch.get_rng_state()))

        def restore(snap=snap):
            model.load_state_dict(snap["model"])
            opt.load_state_dict(deepcopy(snap["optimizer"]))
            torch.set_rng_state(snap["rng"])
        restore(torch.load("local.tmp",weights_only=True))
        update(samples[n])
        assert equal(control,(model.state_dict(),opt.state_dict(),torch.get_rng_state()))
        restore()
        assert equal((model.state_dict(),opt.state_dict(),torch.get_rng_state()),(snap["model"],snap["optimizer"],snap["rng"]))
        update(samples[n])
        replay=deepcopy((model.state_dict(),opt.state_dict(),torch.get_rng_state()))
        foreign=equal(control,replay)
        restore()
        update(samples[n])
        assert equal(replay,(model.state_dict(),opt.state_dict(),torch.get_rng_state()))
        restore()
        print("MICRO",seed,tag+"cross",*map(int,cross),int(foreign))
        for group in opt.param_groups:
            group["lr"]*=0.25
        for batch in samples[n:]:
            update(batch)
        target=Path(tag+"slow.pt")
        torch.save(model.state_dict(),target)
        report[tag]=dict(trigger=True,start=n,local_verified=True,cross=cross,foreign=foreign,sha=study.checksum(target))
        print("MICRO",seed,tag+"resume",n,192-n)

    data=banks()+[list(reading())]+[list(b) for b in zip(*final())]+[list(b) for b in zip(*unseen())]
    for tag in ("base","highend","high","highslow","lowend","low","lowslow"):
        if tag=="base":
            weights=state
        else:
            key=tag[:3] if tag.startswith("low") else "high"
            if tag.endswith("end") or not prior[key]["trigger"]:
                weights=torch.load(root/(key+"end.pt"),weights_only=True)
            elif tag.endswith("slow"):
                weights=torch.load(tag+".pt",weights_only=True)
            else:
                weights=torch.load(root/(key+".pt"),weights_only=True)["model"]
        model.load_state_dict(weights)
        hits=assess(data)
        if not tag.endswith("slow"):
            assert hits[:14]==prior[tag+"_hits"]
        report[tag+"_hits"]=hits
        print("MICRO",seed,tag,*map(sum,hits),sum(a*b for h in hits[-4:] for a,b in zip(h[::2],h[1::2])))
    Path("report.json").write_text(json.dumps(report))


if __name__=="__main__":
    main(int(sys.argv[1]))
