"""Synthetic minimal contrast pairs; family splits fixed before training."""
from collections import Counter

GROUPS={
 "train":(("koret","orkesteret","Ada"),("verkstedet","kontoret","Emil"),
          ("håndballaget","fotballaget","Nora"),("leseklubben","filmklubben","Ivar"),
          ("sykurset","malekurset","Mina"),("hagelaget","borettslaget","Lea"),
          ("teatergruppen","dansegruppen","Jonas"),("skolekorpset","jazzbandet","Oda")),
 "validation":(("frimerkeklubben","sjakkgruppen","Sara"),("turgruppen","løpegruppen","Erik")),
 "test":(("roklubben","seilklubben","Tora"),("keramikkgruppen","glassgruppen","Aksel"),
         ("kartgruppen","fotogruppen","Sofie"),("fuglegruppen","naturgruppen","Lars")),
}
LEXICAL={
 "train":(
 ("blad","Hun leste et blad på bussen.","Hun plukket et blad fra planten.","Tidsskrift","Plantedel"),
 ("krone","Dronningen bar en krone.","En krone lå i lommeboken.","Hodepryd","Mynt"),
 ("mus","En mus spiste ost.","Hun klikket med en mus.","Dyr","Dataverktøy"),
 ("rot","En rot vokste under jorden.","Det var rot i skapet.","Plantedel","Uorden"),
 ("mål","Han scoret et mål.","Målet var å lære mer.","Scoring","Hensikt"),
 ("bank","Hun sparte penger i en bank.","Hun hørte et bank på døra.","Finansinstitusjon","Slag")),
 "validation":(
 ("fot","Han skadet en fot.","Båten var tjue fot lang.","Kroppsdel","Lengdemål"),
 ("linje","Hun tegnet en linje.","Han leste en linje i boken.","Strek","Tekstrad")),
 "test":(
 ("fjær","En fjær løsnet fra fuglen.","En fjær i maskinen brakk.","Del av fjærdrakt","Elastisk mekanisme"),
 ("tang","Hun grep bolten med en tang.","Hun fant tang i vannet.","Verktøy","Havplante"),
 ("nett","Fiskeren reparerte et nett.","Hun bestilte varen på nett.","Fiskeredskap","Internett"),
 ("pære","Hun spiste en moden pære.","Hun skrudde en ny pære i lampen.","Frukt","Lyspære")),
}

def pairs(split):
    out=[]
    def add(key,kind,texts,question,options,corrects):
        pair_id=split+":"+key
        out.append(dict(id=pair_id,kind=kind,tasks=[
            dict(id=pair_id+":"+str(i),pair_id=pair_id,kind=kind,text=text,
                 question=question,options=list(options),correct=corrects[i])
            for i,text in enumerate(texts)]))
    for i,(a,b,name) in enumerate(GROUPS[split]):
        first=f"Alle i {a} møtte tirsdag. {name} er medlem av {a}."
        add(str(i)+":negation","negation",
            (first+f" {name} møtte tirsdag.",first+f" {name} møtte ikke tirsdag."),
            "Er utsagnene logisk forenlige?",
            ("Forenlige","Motstridende"),(0,1))
        start=f"Ingen i {a} møtte onsdag."
        add(str(i)+":scope","scope",
            (start+f" {name} var medlem av {a} og møtte onsdag.",
             start+f" {name} var bare medlem av {b}, ikke {a}, og møtte onsdag."),
            "Er utsagnene logisk forenlige?",
            ("Forenlige","Motstridende"),(1,0))
    for word,a,b,sense1,sense2 in LEXICAL[split]:
        add("lex:"+word,"semantic",(a,b),f"Hva betyr ordet {word} her?",
            (sense1,sense2),(0,1))
    return out

def tasks(split):
    return [t for p in pairs(split) for t in p["tasks"]]

def audit():
    result={}
    seen=set()
    texts=set()
    for split in ("train","validation","test"):
        ps=pairs(split)
        for p in ps:
            a,b=p["tasks"]
            if (p["id"] in seen or a["text"]==b["text"] or a["options"]!=b["options"]
                    or a["question"]!=b["question"] or {a["correct"],b["correct"]}!={0,1}):
                raise ValueError("Invalid contrast pair")
            seen.add(p["id"])
            for t in (a,b):
                if t["text"] in texts:
                    raise ValueError("Repeated passage")
                texts.add(t["text"])
        result[split]=dict(pairs=len(ps),tasks=2*len(ps),
                           kinds=dict(sorted(Counter(p["kind"] for p in ps).items())))
    return result
