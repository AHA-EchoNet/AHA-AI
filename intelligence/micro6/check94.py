"""Paired evaluation with explicit evidence offsets."""
from pathlib import Path
import json
import sys
from causes94 import answer

TOPICS = [
    ("kraftig regn","tette avløp","oversvømmelsen i kjelleren"),
    ("lav vannstand","høy etterspørsel","økningen i strømprisen"),
    ("nye bussruter","lavere billettpriser","veksten i passasjertall"),
    ("kald luft","høy luftfuktighet","isen på vinduet"),
    ("langvarig tørke","sterk vind","spredningen av brannen"),
    ("økt trafikk","tung last","slitasjen på veien"),
    ("lavere husleie","flere studieplasser","tilflyttingen til byen"),
    ("bedre isolasjon","mildere vintre","nedgangen i energibruk"),
]


def cases(x,z,y):
    yield f"{x} bidro til {y}.","yes","unknown"
    yield f"Både {x} og {z} førte til {y}.","yes","no"
    yield f"{y} skyldtes bare {x}.","yes","yes"
    yield f"{x} bidro ikke til {y}.","no","no"
    yield f"{z} bidro til {y}.","unknown","no"
    yield f"{x} eller {z} førte til {y}.","unknown","unknown"
    yield f"{x} bidro til {y}. {x} bidro ikke til {y}.","conflict","conflict"
    yield f"Rapporten nevner {x} og {y}.","unknown","unknown"


def check():
    totals = dict(questions=0,correct=0,quotes=0)
    for x,z,y in TOPICS:
        for text,contribution,sole in cases(x,z,y):
            for q,expected in [(f"Bidro {x} til {y}?",contribution),
                               (f"Var {x} den eneste årsaken til {y}?",sole)]:
                result = answer(text,q)
                totals["questions"]+=1
                totals["correct"]+=int(result["status"]==expected)
                for r in result["evidence"]:
                    if text[r["start"]:r["end"]]!=r["quote"]:
                        raise ValueError("quote offset")
                    totals["quotes"]+=1
    return totals


def local(root):
    from check76 import CASES
    from catalog import Snapshot
    from passage77 import sources
    snapshot = Snapshot(root)
    if snapshot.rev!=json.loads(Path(__file__).with_name("overlap70.json").read_text())["history_go"]:
        raise ValueError("revision")
    hits = 0
    for path,x,v,y in CASES:
        doc = snapshot.load("data/places/"+path)
        text = doc.get("popupDesc") or next(t for t in sources(doc) if x in t)
        direct = answer(text,f"Bidro {x} til {y}?")
        hits += int(direct["status"]=="yes" and any(
            r["quote"]==f"{x} {v} {y}." for r in direct["evidence"]))
        hits += int(answer(text,f"Var {x} den eneste årsaken til {y}?")["status"]=="unknown")
    return dict(total=6,correct=hits)


if __name__=="__main__":
    print(json.dumps(check()))
    if len(sys.argv)>1:
        print(json.dumps(local(Path(sys.argv[1]))))
