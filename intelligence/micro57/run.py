"""Factorial polarity transfer with paired, fixed-budget controls."""
import sys,json,random
from pathlib import Path
from micro51.run import PEOPLE,batches,reading,banks,study


def groups(test=False,balanced=True):
    names="Rakel Erlend Mikkel Iselin Toril Amalie Guro Tormod".split() if test else PEOPLE
    verbs="padlet plystret hoppet vinket".split() if test else "sang danset spilte tegnet syklet leste".split()
    for a in names:
        for v in verbs:
            for style in range(2):
                questions=[("Er det sant","Er det usant"),("Er det riktig","Er det feil")][style]
                if not balanced:
                    questions=(questions[0],("Er det riktig","Er det sant")[style])
                if test:
                    questions=[("Er det korrekt","Er det galt"),("Stemmer det","Er det uriktig")][style]
                group=[]
                for j,q in enumerate(questions):
                    for neg in (0,1):
                        n=" ikke" if neg else ""
                        sentence=(f"{a} {v}{n} i går.",f"På mandag {v} {a}{n}.")[style]
                        if test:
                            sentence=(f"Etter lunsj {v} {a}{n}.",f"{a} {v}{n} den kvelden.")[style]
                        group.append((f"{sentence} {q} at {a} {v}?",neg^int(j==1 and balanced)))
                yield group


def schedule(seed,mode):
    pool=list(groups(False,mode=="four"))
    random.Random(seed+17).shuffle(pool)
    for b,g in zip(batches(seed,"mix"),pool):
        yield b if mode=="mix" else g+b[4:]


def audit(seed):
    test=list(groups(True))
    assert len(test)==64 and all([y for t,y in g]==[0,1,1,0] for g in test)
    held={t for g in test for t,y in g}
    assert len(held)==256
    held.update(t for bank in banks()+[list(reading())] for t,y in bank)
    for mode in ("mix","direct","four"):
        rows=list(schedule(seed,mode))
        assert len(rows)==192 and all(len(b)==20 and sum(y for t,y in b)==10 for b in rows)
        assert not held.intersection(t for b in rows for t,y in b)
    for a,b in zip(schedule(seed,"direct"),schedule(seed,"four")):
        assert a[4:]==b[4:] and a[:2]==b[:2]
        assert [t.split(".")[0] for t,y in a]==[t.split(".")[0] for t,y in b]


def main(seed):
    import torch
    audit(seed)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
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
    report={}
    for mode in ("mix","direct","four"):
        model.load_state_dict(state)
        torch.manual_seed(seed)
        model.train()
        opt=torch.optim.AdamW(model.parameters(),lr=3e-5)
        for b in schedule(seed,mode):
            opt.zero_grad()
            loss=torch.nn.functional.cross_entropy(study.scores(model,[enc(t) for t,y in b]),torch.tensor([y for t,y in b]))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        target=Path(mode+".pt")
        torch.save(model.state_dict(),target)
        report[mode+"_sha"]=study.checksum(target)
    data=banks()+[list(reading()),[r for g in groups(True) for r in g]]
    for mode in ("base","mix","direct","four"):
        model.load_state_dict(state if mode=="base" else torch.load(mode+".pt",weights_only=True))
        hits=assess(data)
        if mode=="base":
            assert hits[:9]==meta["base"]["hits"]
        old,new=hits[1],hits[-1]
        report[mode]=hits
        print("MICRO",seed,mode,*map(sum,hits),*[sum(h[i::4]) for h in (old,new) for i in range(4)],
              sum(all(new[i:i+4]) for i in range(0,len(new),4)))
    Path("report.json").write_text(json.dumps(report))


if __name__=="__main__":
    main(int(sys.argv[1]))
