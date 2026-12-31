"""Fixed-budget paired experiment. Only training() is used for updates."""
from pathlib import Path
import hashlib
import json
import random
import sys

from premise.probe import pairs

SEEDS = (42, 43, 44)
STEPS = 180
ARMS = ("before", "control", "trained")


def training():
    names = "Else Geir Vera Knut Unni Peder Rolf Aneka".split()
    verbs = "tegnet smilte snublet nikket trente syklet malte ropte".split()
    for i,a in enumerate(names):
        b = names[(i+1)%len(names)]
        for verb in verbs:
            for pos in (True, False):
                for direct in (True, False):
                    label = int(pos != direct)  # Ja=0, Nei=1
                    truth = "sant" if direct else "usant"
                    question = f"Er det {truth} at {a} {verb}?"
                    yield f"{a} {verb}{'' if pos else ' ikke'}. {question}", label
                    group = "Alle" if pos else "Ingen"
                    yield f"{a} var der. {group} som var der {verb}. {question}", label
                    if verb == verbs[0]:
                        x,y = (a,b) if direct else (b,a)
                        yield f"{a} kom {'før' if pos else 'etter'} {b}. Kom {x} før {y}?", label


def development():
    for i,(topic,ps,q,yes) in enumerate(pairs()):
        for j,p in enumerate(ps):
            yield p+" "+q, int(yes != (j==0)), f"{topic}-{i}"


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(tok,text):
    from aha_tokenizer import BOS, EOS
    prefix = [BOS]+tok.encode("Spørsmål: "+text+"\nSvar:")
    return [(prefix+tok.encode(" "+o)+[EOS],len(prefix)) for o in ("Ja","Nei")]


def scores(model, rows):
    import torch
    from torch.nn.utils.rnn import pad_sequence
    from aha_tokenizer import PAD
    seq, start = zip(*(item for row in rows for item in row))
    x = pad_sequence([torch.tensor(s) for s in seq],batch_first=True,padding_value=PAD)
    mask = (torch.arange(1,x.size(1))[None,:] >= torch.tensor(start)[:,None]) & (x[:,1:] != PAD)
    logits = model(x[:,:-1])[mask]
    logp = logits.log_softmax(-1).gather(1,x[:,1:][mask].unsqueeze(1))
    return (torch.zeros_like(mask,dtype=logp.dtype).masked_scatter(mask,logp.flatten()).sum(1)
            /mask.sum(1)).reshape(-1,2)


def load(seed):
    from baseline import open_model
    root = Path("frozen")
    ck = root/str(seed)/"micro-best.pt"
    if checksum(ck)!=json.loads((root/f"result-{seed}.json").read_text())["sha256"]:
        raise ValueError("Unexpected weights")
    return open_model(ck,root/"tok.json")[:2]


def fit(seed):
    import torch
    from academy_relation_curriculum import audit
    audit()
    model,tok = load(seed)
    pool = list(training())
    rows = [encode(tok,t) for t,_ in pool]
    for arm in ARMS[1:]:
        model,_ = load(seed)
        model.train()
        torch.manual_seed(seed)
        opt = torch.optim.AdamW(model.parameters(),lr=0.0003)
        rng = random.Random(seed)
        shuffle = random.Random(seed+100)
        for step in range(STEPS):
            indices = rng.sample(range(len(rows)),12)
            labels = [pool[i][1] for i in indices]
            if arm=="control":
                shuffle.shuffle(labels)
            loss = torch.nn.functional.cross_entropy(scores(model,[rows[i] for i in indices]),torch.tensor(labels))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        torch.save(model.state_dict(),arm+".pt")


def read(name,digest):
    p = Path("reserve")/name
    if checksum(p)!=digest:
        raise ValueError(name)
    return [json.loads(line) for line in p.read_text().splitlines()]


def grade(pred,keys):
    groups = {}
    for guess,(label,pair) in zip(pred,keys,strict=True):
        groups.setdefault(pair,[]).append(guess==label)
    if any(len(g)!=2 for g in groups.values()):
        raise ValueError("Pair length")
    return [sum(map(sum,groups.values())),sum(map(all,groups.values()))]


def evaluate(seed):
    import torch
    from baseline import predict
    q = read("questions.jsonl","21db15bf05c53602c207ef941d2da8708ef71ff9023dee39381fc505397c3ce5")
    dev = list(development())
    pool = list(training())
    sets = {"practice":[t for t,_ in pool],"open":[t for t,_,_ in dev],"reserve":[r["question"] for r in q]}
    if len(set().union(*map(set,sets.values())))!=sum(map(len,sets.values())):
        raise ValueError("Repeated question")
    result = {}
    for arm in ARMS:
        model,tok = load(seed)
        if arm!="before":
            model.load_state_dict(torch.load(arm+".pt",weights_only=True))
        model.eval()
        result[arm] = {}
        with torch.no_grad():
            for name,texts in sets.items():
                rows = [encode(tok,t) for t in texts]
                out = torch.cat([scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
                if not torch.isfinite(out).all():
                    raise ValueError("Nonfinite")
                ref = predict(model,tok,dict(schema="aha/1",mode="closed",id="ref",sources={},
                                            question=texts[0],options=["Ja","Nei"]))
                torch.testing.assert_close(out[0],torch.tensor(ref["scores"]),atol=1e-4,rtol=1e-4)
                result[arm][name] = [0 if a>b else 1 if b>a else -1 for a,b in out.tolist()]
    key = read("key.jsonl","8240be6e7f5aebded8943589815ee6ddfc10e7af871c7bc13b574efe1a4f685b")
    assert [r["id"] for r in key]==[r["id"] for r in q]
    labels = [(int(r["answer"]=="Nei"),r["pair"]) for r in key]
    for arm,r in result.items():
        practice = sum(x==y for x,(_,y) in zip(r["practice"],pool,strict=True))
        by = {}
        for topic in ("tid","negasjon","mengde"):
            items = [(p,k) for p,k in zip(r["reserve"],labels) if k[1].startswith(topic+"-")]
            by[topic] = grade(*zip(*items))
        print("MICRO",seed,arm,practice,grade(r["open"],[(y,k) for _,y,k in dev]),grade(r["reserve"],labels),by)
    Path("results.json").write_text(json.dumps(result))


if __name__=="__main__":
    import torch
    torch.set_num_threads(2)
    {"fit":fit,"evaluate":evaluate}[sys.argv[1]](int(sys.argv[2]))
