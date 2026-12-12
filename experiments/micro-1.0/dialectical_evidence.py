"""Separate synthetic evidence-sensitivity diagnostic. Never used for training."""
import json
from pathlib import Path
EVIDENCE=Path(__file__).resolve().parents[1]/"insight-bridge"/"dialectical-evidence-cases.json"

def norm(text):
    return " ".join(text.casefold().split())

def evidence_cases(existing, path=EVIDENCE):
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("format")!="aha-dialectical-evidence-v1" or data.get("mode")!="synthetic":
        raise ValueError("Synthetic evidence fixture required")
    known={norm(s["claim"]) for split in existing for c in split for s in (c["prior"],c["incoming"])}
    groups=data["groups"]
    if len(groups)!=8 or len({g["id"] for g in groups})!=8:
        raise ValueError("Expected eight distinct groups")
    rows=[]
    def check_sentences(lines):
        if not isinstance(lines,list) or len(lines)!=2 or any(not isinstance(x,str) or not x.strip() for x in lines):
            raise ValueError("Two nonempty source sentences required")
    for g in groups:
        if set(g)!={"id","prior","incoming_claim","support","insufficient"} or ":" in g["id"]:
            raise ValueError("Invalid evidence group")
        for claim in (g["prior"]["claim"],g["incoming_claim"]):
            k=norm(claim)
            if not k or k in known:
                raise ValueError("Repeated claim")
            known.add(k)
        for lines in (g["prior"]["sentences"],g["support"],g["insufficient"]):
            check_sentences(lines)
        if list(map(norm,g["support"]))==list(map(norm,g["insufficient"])):
            raise ValueError("Evidence variants must differ")
        for label,field in ((True,"support"),(False,"insufficient")):
            rows.append({"id":g["id"]+":"+field,"prior":g["prior"],
                         "incoming":{"claim":g["incoming_claim"],"sentences":g[field]},
                         "worth_review":label})
    return rows

def claims_only(cases):
    return [{**c,"prior":{**c["prior"],"sentences":[]},"incoming":{**c["incoming"],"sentences":[]}} for c in cases]

def evidence_metrics(result):
    groups={}
    for row in result["predictions"]:
        group,kind=row["id"].split(":")
        if kind not in ("support","insufficient") or row["expected"]!=int(kind=="support") or kind in groups.setdefault(group,{}):
            raise ValueError("Invalid evidence predictions")
        groups[group][kind]=row
    if not groups or any(set(g)!={"support","insufficient"} for g in groups.values()):
        raise ValueError("Incomplete evidence pair")
    return {**result,"evidence_pairs":len(groups),
            "both_correct":sum(all(r["prediction"]==r["expected"] for r in g.values()) for g in groups.values()),
            "correct_direction_changes":sum(g["support"]["prediction"]==1 and g["insufficient"]["prediction"]==0 for g in groups.values()),
            "unchanged_answer":sum(g["support"]["prediction"] is not None and g["support"]["prediction"]==g["insufficient"]["prediction"] for g in groups.values())}
