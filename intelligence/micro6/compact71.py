"""Manually adapted reading items. Never approve or train from this script."""
import json
from pathlib import Path
import sys
from pilot70 import draft, digest

ITEMS = {
"tretten_kirke": ("Tårnet kom omkring 1807. Kirken ble hvit i 1875.", "Kom tårnet først?", "Kom hvitmalingen først?"),
"ringebu_prestegard": ("Begge stabburene fikk vern. Fjøset fikk ikke vern.", "Ble stabburene fredet?", "Ble fjøset fredet?"),
"sondeled_kirke_risor": ("Kirken ble utvidet i 1768 og fikk bordkledning noen år senere.", "Kom utvidelsen først?", "Kom kledningen først?"),
"homborsund_fyr_grimstad": ("Fyret ble automatisert i 1987 og avbemannet i 1992.", "Kom automatikken først?", "Forsvant folkene først?"),
"landvik_kirke_grimstad": ("Stein fra kirken ble brukt i grunnmuren og i hus i nabolaget.", "Ble stein brukt i nabohus?", "Ble all stein på tomta?"),
"laudal_kraftverk_lindesnes": ("Vannet fra Bjelland driver også turbinene ved Laudal.", "Brukes vannet to ganger?", "Brukes vannet bare én gang?"),
"brokke_kraftverk_valle": ("Ved full effekt gir 440 MW i to timer 880 MWh.", "Gjelder summen to timer?", "Gjelder summen én time?"),
"finnskogbanen": ("Bilen bruker 25 sekunder på asfalt og like lenge på grus.", "Tar delene like lang tid?", "Tar grusen lengst tid?"),
"giske_kyrkje": ("Ekteskap knyttet stormenn til kongemakten.", "Knyttet slektsbånd dem sammen?", "Holdt slektsbånd dem adskilt?"),
"audunborg_hegrenes": ("Stedene viser både vekst og fall i Auduns makt.", "Viser de begge fasene?", "Viser de bare veksten?"),
"kalvskinnet_slagsted": ("Sverre beseiret Erling i 1179.", "Tapte Erling?", "Tapte Sverre?"),
"bratsberg_gard": ("Lokal makt på gården fikk betydning for rikspolitikken.", "Påvirket den riket?", "Var virkningen bare lokal?"),
"bohus_festning_bagaholmen": ("Den tidligere norske grensefestningen ligger nå utenfor Norge.", "Er den utenfor Norge nå?", "Er den i Norge nå?"),
"frostatinget_logtun": ("Lokale ting ble senere del av rikets rettsordning.", "Ble de del av en større helhet?", "Ble de stående utenfor?")
}


def compact(root):
    review = draft(root)
    if set(review["pairs"]) != set(ITEMS):
        raise ValueError("pilot changed")
    for key,(passage,yes,no) in ITEMS.items():
        pair = review["pairs"][key]
        pair.update(adapted=passage, yes=yes, no=no)
        review["approvals"][key]["pair_sha256"] = digest(json.dumps(pair,sort_keys=True).encode())
    return review


def audit(root, path):
    from aha_tokenizer import load
    from semantic import study
    from places import fields, pieces
    from editorial import scan
    from train_places import protect_holdout
    tok,_ = load(path)
    original, short = draft(root), compact(root)
    protect_holdout(short["approvals"],short["pairs"])
    result = {}
    for row in scan(root):
        key = row["id"]
        if key not in ITEMS:
            continue
        p = original["pairs"][key]
        doc = json.loads((Path(root)/row["path"]).read_text())
        full = list(pieces(fields(doc)[p["field"]]))[p["index"]]
        def lengths(prefix,pair):
            return [max(len(seq)-1 for seq,_ in study.encode(tok,prefix+pair[q])) for q in ("yes","no")]
        c = short["pairs"][key]
        result[key] = dict(original=lengths(full+" ",p), adapted=lengths(c["adapted"]+" ",c),
                           control=lengths("",c), split=short["approvals"][key]["split"])
    return dict(revision=short["revision"],tokenizer=digest(path.read_bytes()),block=128,
                training=False,items=result)


if __name__ == "__main__":
    print(json.dumps(audit(sys.argv[1],Path(sys.argv[2])) if len(sys.argv)==3 else compact(sys.argv[1]),
                     ensure_ascii=False,indent=2))
