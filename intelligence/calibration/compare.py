"""Paired threshold analysis on the fixed open 1.2 scores only."""
import json
from pathlib import Path
from math import isfinite
from premise.probe import pairs, summarize

METHODS = ("raw", "blank", "question")


def analyze(doc):
    baseline = doc["summary"]["blank"]
    rows = doc["rows"]
    for row, (topic, premises, query, yes) in zip(rows, pairs(), strict=True):
        family, question, texts, label, (a,b), control = row
        if (family, question, tuple(texts)) != (topic, query, premises) or label is not yes:
            raise ValueError("Mismatch with the frozen bank")
        if not all(isfinite(v) for v in (baseline, a,b,control)):
            raise ValueError("Nonfinite margin")
    if summarize(rows) != {k:doc["summary"]["all"][k] for k in summarize(rows)}:
        raise ValueError("Baseline mismatch")
    report = {}
    for topic in ("tid","negasjon","mengde","all"):
        part = [r for r in rows if topic in (r[0],"all")]
        original = None
        report[topic] = {}
        for method in METHODS:
            adjusted = []
            for family, question, texts, yes, scores, control in part:
                threshold = {"raw":0, "blank":baseline, "question":control}[method]
                adjusted.append((family,question,texts,yes,[x-threshold for x in scores],control))
            hits = [int((x if truth else -x)>0)
                    for _,_,_,yes,scores,_ in adjusted
                    for x,truth in zip(scores,(yes,not yes))]
            if original is None:
                original = hits
            groups = {}
            for i, (family, _, texts, _, _, _) in enumerate(adjusted):
                groups.setdefault((family,tuple(texts)),[]).extend(hits[2*i:2*i+2])
            if any(len(g)!=4 for g in groups.values()):
                raise ValueError("Missing reversed question")
            report[topic][method] = dict(summarize(adjusted),
                both_directions=sum(all(g) for g in groups.values()),
                gained=sum(a<b for a,b in zip(original,hits)),
                lost=sum(a>b for a,b in zip(original,hits)),
                ties=sum(x==0 for r in adjusted for x in r[4]))
    return report


if __name__ == "__main__":
    results = {}
    for seed in (42,43,44):
        doc = json.loads(Path(f"input/probe-{seed}.json").read_text())
        r = analyze(doc)
        results[seed] = dict(checkpoint=doc["sha256"],report=r)
        for m in METHODS:
            print("MICRO",seed,m,*[r["all"][m][k] for k in
                ("correct","whole","both_directions","gained","lost","ties")],
                *[r[t][m]["whole"] for t in ("tid","negasjon","mengde")])
    Path("calibration.json").write_text(json.dumps(results,indent=2))
