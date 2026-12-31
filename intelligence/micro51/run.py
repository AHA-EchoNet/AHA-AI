"""Fixed-budget replay and Norwegian reading study."""
import sys,json,random
from pathlib import Path
from micro5.run import banks,study,audit
from micro5.corpus import training,blocks,PEOPLE

def extra():
    for x in PEOPLE:
        for v in ("sang","danset","tegnet","leste"):
            for q in (f"{v.capitalize()} {x}?",f"Stemmer det at {x} {v}?"):
                yield [(f"{x} gikk inn. Der {v} {x}{neg}. "+q,k) for k,neg in enumerate((""," ikke"))]
            yield [(f"{x} var på øvelsen. {word} der {v}. {v.capitalize()} {x}?",k) for k,word in enumerate(("Alle","Ingen"))]
            yield [(f"{x} {v}. Det var {time} pausen. {v.capitalize()} {x} før pausen?",k) for k,time in enumerate(("før","etter"))]

def reading():
    for t,a,b in [
        ("Mira tok av seg skoene. Hun lot jakken være på.","Beholdt Mira jakken på?","Tok Mira av seg jakken?"),
        ("Klokka slo ni. Først da åpnet butikken.","Var butikken stengt før ni?","Åpnet den før ni?"),
        ("Pia løp i mål før Jan. Kim kom sist.","Slo Pia Jan?","Kom Kim først?"),
        ("Alle dro til fjells unntatt Ivar. Han ble hjemme.","Ble Ivar hjemme?","Dro alle til fjells?"),
        ("Sofie fant et brev. Det sto ingen avsender på det.","Fant Sofie et brev?","Var avsenderen oppgitt?"),
        ("Hos Mats malte Una et portrett av Erik.","Var Una kunstneren?","Var Erik kunstneren?"),
        ("Ingen møtte opp. Salen forble tom.","Var salen tom?","Kom det noen?"),
        ("Vera leste ferdig boka. Etterpå sovnet hun.","Leste Vera før hun sovnet?","Sovnet hun før hun var ferdig?"),
        ("Toget sto stille. Det hadde ennå ikke gått.","Sto toget stille?","Hadde toget gått?"),
        ("Ada var med på turen. Alle på turen fikk suppe.","Fikk Ada suppe?","Ble Ada uten suppe?"),
        ("Sola gikk ned. Så tente Ola lampen.","Ble lampen tent etter solnedgang?","Tente Ola lampen før solnedgang?"),
        ("Liv ville synge. Hun sang likevel ikke.","Lot Liv være å synge?","Sang Liv?")]:
        yield from [(t+" "+a,0),(t+" "+b,1)]

def batches(seed,mode):
    rng=random.Random(seed)
    old=list(zip(*blocks()))
    fresh=training()
    more=list(extra())
    rng.shuffle(fresh)
    rng.shuffle(more)
    for i in range(192):
        batch=[]
        for j in range(10):
            pool=old[(i+j)%3]
            k=rng.randrange(0,len(pool),4)
            row=pool[k:k+2]
            if mode!="repeat" and j<4:
                row=fresh[4*i+j]
            if mode=="varied" and j==3:
                row=more[i]
            batch.extend(row)
        yield batch

def check():
    audit()
    held={s for b in banks()+[list(reading())] for s,y in b}
    assert len(list(extra()))==256 and len(list(reading()))==24
    for mode in ("repeat","mix","varied"):
        rows=list(batches(42,mode))
        assert len(rows)==192
        for b in rows:
            assert len(b)==20 and sum(y for t,y in b)==10
            assert not held.intersection(t for t,y in b)

def main(seed):
    import torch
    check()
    torch.set_num_threads(2)
    model,tok=study.load(seed)
    root=Path("previous")
    meta=json.loads((root/"micro5.json").read_text())
    data=banks()+[list(reading())]
    cache={}
    def enc(t):
        if t not in cache:
            cache[t]=study.encode(tok,t)
        return cache[t]
    report={}
    @torch.no_grad()
    def evaluate(tag):
        model.eval()
        hits=[]
        for bank in data:
            rows=[enc(t) for t,y in bank]
            z=torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(z).all()
            hits.append([int(r[y]>r[1-y]) for r,(_,y) in zip(z,bank)])
        if tag in meta:
            assert hits[:9]==meta[tag]["hits"]
        report[tag]=hits
        print("MICRO",seed,tag,*map(sum,hits),*[sum(a*b for a,b in zip(h[::2],h[1::2])) for h in hits[4:]],flush=True)

    for tag in ("qa","joint","base"):
        path=root/("old/varied.pt" if tag=="base" else tag+".pt")
        assert study.checksum(path)==(meta["source"] if tag=="base" else meta[tag]["sha256"])
        state=torch.load(path,weights_only=True)
        model.load_state_dict(state)
        evaluate(tag)
    for tag in ("repeat","mix","varied"):
        torch.manual_seed(seed)
        model.load_state_dict(state)
        model.train()
        opt=torch.optim.AdamW(model.parameters(),lr=0.0001)
        for batch in batches(seed,tag):
            opt.zero_grad()
            loss=torch.nn.functional.cross_entropy(study.scores(model,[enc(t) for t,y in batch]),torch.tensor([y for t,y in batch]))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        path=Path(tag+".pt")
        torch.save(model.state_dict(),path)
        model.load_state_dict(torch.load(path,weights_only=True))
        assert any(not torch.equal(p,state[n]) for n,p in model.named_parameters())
        report[tag+"_sha"]=study.checksum(path)
        evaluate(tag)
    Path("report.json").write_text(json.dumps(report))

if __name__=="__main__":
    main(int(sys.argv[1]))
