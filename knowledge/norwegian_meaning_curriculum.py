"""Synthetic meaning preservation exercises, not approved trainer records."""
from collections import Counter

# category, original, equivalent revision, meaning-changing revision
CASES = (
    ("negation","Hun avviste ikke forslaget.","Hun sa ikke nei til forslaget.","Hun avviste forslaget."),
    ("negation","Ingen av barna sov.","Alle barna var våkne.","Noen av barna sov."),
    ("modality","Det kan bli regn.","Det er mulig at det blir regn.","Det blir regn."),
    ("modality","Han må levere rapporten.","Han er nødt til å levere rapporten.","Han kan velge å levere rapporten."),
    ("quantity","Tre av fem svarte.","Av fem personer svarte tre.","Fem personer svarte."),
    ("quantity","Minst ti deltok.","Ti eller flere deltok.","Nøyaktig ti deltok."),
    ("time","Hun kom før møtet begynte.","Hun ankom før møtestart.","Hun kom etter møtestart."),
    ("time","Butikken åpner først på mandag.","Butikken åpner ikke før mandag.","Butikken åpner på søndag."),
    ("attribution","Legen mente at tiltaket kunne hjelpe.","Ifølge legen kunne tiltaket hjelpe.","Tiltaket hjalp."),
    ("attribution","Vitnet sa at bilen var blå.","Ifølge vitnet var bilen blå.","Det er bekreftet at bilen var blå."),
    ("causality","Veien ble stengt på grunn av flommen.","Flommen førte til at veien ble stengt.","Flommen oppstod fordi veien ble stengt."),
    ("causality","Hun gikk hjem fordi hun var sliten.","Trettheten var grunnen til at hun gikk hjem.","Hun ble sliten fordi hun gikk hjem."),
)

def build():
    rows=[]
    for i,(category,original,equivalent,changed) in enumerate(CASES):
        options=[equivalent,changed] if i%2==0 else [changed,equivalent]
        rows.append(dict(id=f"meaning-v1:{i}",category=category,original=original,
                         options=options,correct=i%2,training_approved=False))
    return dict(format="aha-meaning-curriculum-v1",mode="synthetic",
                cases=rows,categories=dict(Counter(r["category"] for r in rows)),
                independent_evaluation=False,training_authorized=False)

def grade(responses):
    rows={r["id"]:r for r in build()["cases"]}
    if not isinstance(responses,dict) or not set(responses)<=set(rows):
        raise ValueError("Unknown exercise")
    if any(type(v) is not int or v not in (0,1) for v in responses.values()):
        raise ValueError("Invalid response")
    return dict(answered=len(responses),correct=sum(v==rows[k]["correct"] for k,v in responses.items()),
                total=len(rows),independent_evaluation=False)
