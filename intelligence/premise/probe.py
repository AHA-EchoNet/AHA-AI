"""Frozen checkpoint diagnostic. Never pass gold labels to predict()."""
import hashlib
import json
from pathlib import Path

NAMES = ("Liv", "Mia", "Per", "Bo", "Eva", "Kim", "Ida", "Jan")
VERBS = ("sang", "danset", "lo", "løp", "vant", "hoppet", "sov", "spilte")


def pairs():
    for i, a in enumerate(NAMES):
        b = NAMES[(i+1) % len(NAMES)]
        v = VERBS[i]
        for reverse in (False, True):
            x, y = (b, a) if reverse else (a, b)
            yield "tid", (f"{a} kom før {b}.", f"{a} kom etter {b}."), f"Kom {x} før {y}?", not reverse
            yield "negasjon", (f"{a} {v}.", f"{a} {v} ikke."), (
                f"Er det usant at {a} {v}?" if reverse else f"Er det sant at {a} {v}?"), not reverse
            yield "mengde", (f"{a} var med. Alle som var med {v}.",
                              f"{a} var med. Ingen som var med {v}."), (
                f"Er det usant at {a} {v}?" if reverse else f"Er det sant at {a} {v}?"), not reverse


def summarize(rows):
    oriented = [(a,b) if yes else (-a,-b) for _,_,_,yes,(a,b),_ in rows]
    return dict(n=len(rows),
                correct=sum(int(u > 0)+int(v < 0) for u,v in oriented),
                whole=sum(u > 0 > v for u,v in oriented),
                switch=sum(u*v < 0 for u,v in oriented),
                toward=sum(u > v for u,v in oriented),
                delta=round(sum(u-v for u,v in oriented)/len(rows), 6))


def measure(margin):
    blank = margin("")
    data = []
    for family, premises, question, yes in pairs():
        raw = [margin(p+" "+question) for p in premises]
        data.append((family, question, premises, yes, raw, margin(question)))
    result = {"blank": blank}
    for family in ("tid", "negasjon", "mengde", "all"):
        rows = [r for r in data if family in (r[0], "all")]
        result[family] = summarize(rows)
        result[family]["same_blank"] = sum(x*blank > 0 for r in rows for x in r[4])
        result[family]["same_question"] = sum(x*r[5] > 0 for r in rows for x in r[4])
    return result, data


def main():
    from functools import cache
    import torch
    from baseline import open_model, predict
    torch.set_num_threads(2)
    root = Path("frozen")
    for seed in (42,43,44):
        ck = root/str(seed)/"micro-best.pt"
        prior = json.loads((root/f"result-{seed}.json").read_text())
        if prior["seed"] != seed or hashlib.sha256(ck.read_bytes()).hexdigest() != prior["sha256"]:
            raise ValueError("Checkpoint mismatch")
        model, tok, _ = open_model(ck, root/"tok.json")

        @cache
        def margin(text):
            scores = predict(model, tok, dict(id="probe", schema="aha/1", mode="closed",
                                             sources={}, question=text, options=["Ja","Nei"]))["scores"]
            return scores[0]-scores[1]

        report, data = measure(margin)
        print("MICRO", seed, json.dumps(report))
        Path(f"probe-{seed}.json").write_text(json.dumps(dict(sha256=prior["sha256"],
                                                              summary=report, rows=data)))


if __name__ == "__main__":
    main()
