"""Small-set fit versus name and role transfer, starting from Micro 1.5."""
import json
import sys
from semantic import study

SETS = {"fit":[("Eva","Per"),("Liv","Jan")],
        "mixed":[("Eva","Jan"),("Liv","Per")],
        "new":[("Mona","Erik"),("Tove","Odd"),("Kari","Rune"),("Pia","Lars")]}


def tasks(names):
    for a,b in names:
        for q in (a,b):
            for x,y in ((a,b),(b,a)):
                yield "identity", f"Av {a} og {b} er navnet {x}. Er navnet {q}?", int(q!=x)
                yield "actor", f"{x} hjalp {y}. Var det {q} som hjalp?", int(q!=x)
        for x,y in ((a,b),(b,a)):
            for u,v in ((a,b),(b,a)):
                for word in ("før","etter"):
                    yield "time",f"{x} kom {word} {y}. Kom {u} før {v}?",int((x==u)!=(word=="før"))


def main(seed):
    import torch
    torch.set_num_threads(2)
    model,tok = study.load(seed)
    state = torch.load("old/varied.pt",weights_only=True)
    sets = {k:list(tasks(v)) for k,v in SETS.items()}
    encoded = {t:study.encode(tok,t) for bank in sets.values() for _,t,_ in bank}
    report = {}

    @torch.no_grad()
    def evaluate(tag):
        model.eval()
        report[tag] = {}
        for split,bank in sets.items():
            rows = [encoded[t] for _,t,_ in bank]
            out = torch.cat([study.scores(model,rows[i:i+16]) for i in range(0,len(rows),16)])
            assert torch.isfinite(out).all()
            hits = {k:[] for k in ("identity","actor","time")}
            for logits,(k,_,y) in zip(out,bank):
                hits[k].append(int(logits[y]>logits[1-y]))
            report[tag][split] = hits
            time = hits["time"]
            # Each block of eight has both premise orders, query orders and relation words.
            print("MICRO",seed,tag,split,*map(sum,hits.values()),
                  sum(all(time[i:i+8]) for i in range(0,len(time),8)))
        model.train()

    model.load_state_dict(state)
    evaluate("base")
    for tag,lr in [("slow",0.0001),("fast",0.0005)]:
        model.load_state_dict(state)
        torch.manual_seed(seed)
        opt = torch.optim.AdamW(model.parameters(),lr=lr)
        bank = sets["fit"]
        for step in range(200):
            batch = [bank[i] for i in torch.randperm(len(bank))[:16].tolist()]
            logits = study.scores(model,[encoded[t] for _,t,_ in batch])
            loss = torch.nn.functional.cross_entropy(logits,torch.tensor([y for _,_,y in batch]))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        evaluate(tag)
    with open("diagnostic.json","w") as f:
        json.dump(report,f)


if __name__=="__main__":
    main(int(sys.argv[1]))
