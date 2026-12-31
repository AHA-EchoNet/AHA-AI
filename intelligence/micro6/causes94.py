"""Evidence for contribution vs exclusivity in controlled Norwegian sentences."""
import re

QUESTIONS = (
    ("contributes",r"bidro (.+?) til (.+)"),
    ("contributes",r"var (.+?) en av årsakene til (.+)"),
    ("sole",r"var (.+?) den eneste årsaken til (.+)"),
    ("sole",r"skyldtes (.+?) bare (.+)"),
)
CUES = re.compile(r"\b(kanskje|muligens|kan|trolig|neppe|ifølge|visstnok|eller|hevder|angivelig|om|uklart|kunne)\b")
TERM = r"[\w-]+(?: [\w-]+)*"


def parse(question):
    q = question.strip().casefold()
    for kind,pattern in QUESTIONS:
        m = re.fullmatch(pattern+r"\?",q)
        if m:
            x,y = m.groups()
            if q.startswith("skyldtes "):
                x,y = y,x
            if (x!=y and all(re.fullmatch(TERM,t) for t in (x,y))
                    and not re.search(r"\b(ikke|bare|og|eller)\b",x+" "+y)):
                return kind,x,y
    raise ValueError("unsupported or ambiguous question")


def facts(sentence,effect,extended=False):
    s = sentence.strip().casefold().removesuffix(".")
    if CUES.search(s):
        return
    e = re.escape(effect)
    variants = (
        (rf"det var utelukkende (.+) som utløste {e}","only"),
        (rf"(.+) var en medvirkende årsak til {e}","positive"),
        (rf"{e} hadde to årsaker, (.+ og .+)","positive"),
        (rf"(.+) spilte en rolle for {e}","positive"),
        (rf"(.+) (?:var (?:én|en) av flere (?:faktorer|årsaker) bak|forklarer bare en del av) {e}","shared"),
        (rf"(.+) hadde ingen betydning for {e}","denied"),
        (rf"{e} skyldtes ikke (.+)","denied"),
    ) if extended else ()
    replacement = re.fullmatch(rf"{e} skyldtes ikke ([\w -]+), men ([\w -]+)",s)
    if extended and replacement:
        if not re.search(r"\b(og|ikke|bare|aldri|verken)\b"," ".join(replacement.groups())):
            yield replacement[1],"denied"
            yield replacement[2],"positive"
        return
    for pattern,mode in variants + (
        (rf"(.+) var den eneste årsaken til {e}","only"),
        (rf"{e} skyldtes bare (.+)","only"),
        (rf"(.+) var ikke den eneste årsaken til {e}","not_only"),
        (rf"(.+) bidro ikke til {e}","denied"),
        (rf"(.+) (?:førte ikke til|utløste ikke|forårsaket ikke) {e}","denied"),
        (rf"(.+) (?:bidro til|førte til|utløste|forårsaket) {e}","positive"),
        (rf"{e} skyldtes (.+)","positive"),
    ):
        m = re.fullmatch(pattern,s)
        if not m:
            continue
        names = m[1].removeprefix("både ").split(" og ")
        if mode=="positive" and len(names)==1 and names[0].startswith("det var "):
            return
        if mode!="positive" and len(names)!=1:
            return
        if any(not re.fullmatch(TERM,t) or re.search(
                r"\b(ikke|bare|aldri|verken|hverken|at|uten|ble|hvis|fordi|men)\b",t) for t in names):
            return
        for name in names:
            yield name,mode
        return


def answer(text,question,*,extended=False):
    kind,x,y = parse(question)
    refs,positive,negative,only,partial,others = {},set(),set(),set(),set(),set()
    for m in re.finditer(r"\S[^.!?]*(?:[.!?]|$)",text):
        if m[0].endswith("?"):
            continue
        i = m.start()
        for name,mode in facts(m[0],y,extended):
            refs[i] = dict(start=i,end=m.end(),quote=m[0])
            if name!=x and ((" "+x+" ") in (" "+name+" ") or
                            (" "+name+" ") in (" "+x+" ")):
                continue
            if name!=x:
                if mode=="only":
                    negative.add(i)
                if mode in ("only","positive","shared"):
                    others.add(i)
            elif mode=="only":
                only.add(i)
                positive.add(i)
            elif mode=="shared":
                positive.add(i)
                partial.add(i)
            elif mode=="not_only":
                partial.add(i)
            elif mode=="denied":
                negative.add(i)
            else:
                positive.add(i)
    if kind=="sole":
        yes,no = only,negative|partial|others
    else:
        yes,no = positive,negative
    if (yes and no) or (only and (partial or others)) or (positive and negative):
        status = "conflict"
        ids = positive|negative|only|partial|others
    elif yes:
        status,ids = "yes",yes
    elif no:
        status,ids = "no",no
    else:
        status,ids = "unknown",set()
    return dict(status=status,evidence=[refs[i] for i in sorted(ids)])
