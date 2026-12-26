"""Synthetic contrast pairs with distinct entities across training splits."""
from collections import Counter
from academy_context_pairs import pairs as original_pairs

FAMILIES={
    "train":(
        ("Anna","Bjørn","Clara","huset","bilen","regn","vanning"),
        ("David","Ella","Fredrik","bordet","stolen","varme","gjødsling"),
        ("Greta","Hans","Ida","skapet","døren","vind","beskjæring"),
        ("Jens","Kari","Lars","vinduet","porten","kulde","drenering"),
        ("Maja","Nils","Oline","taket","veggen","sol","skygge"),
        ("Per","Rita","Sander","gulvet","trappen","tørke","jordskifte"),
        ("Tina","Ulf","Vera","skipet","båten","frost","tildekking"),
        ("William","Ylva","Åse","toget","bussen","lys","omplanting"),
    ),
    "validation":(
        ("Aina","Birk","Celine","brevet","pakken","snø","isolering"),
        ("Daniel","Eirin","Finn","glasset","koppen","hagl","skjerming"),
    ),
    "test":(
        ("Guro","Håkon","Ingrid","speilet","lampen","dugg","lufting"),
        ("Jorunn","Knut","Linn","teppet","matten","tåke","oppvarming"),
        ("Magnus","Nina","Olav","bildet","rammen","is","avkjøling"),
        ("Pia","Ruben","Siri","heftet","hyllen","yr","tildekking"),
    ),
}
# Fixed gender forms; each noun's definite form signals grammatical gender.
def pairs(split):
    result=[]
    def add(key,kind,texts,question,options,corrects):
        pid="extended:"+split+":"+key
        result.append(dict(id=pid,kind=kind,tasks=[
            dict(id=pid+":"+str(i),pair_id=pid,kind=kind,text=text,
                question=question,options=list(options),correct=corrects[i])
            for i,text in enumerate(texts)]))
    for i,(a,b,c,n1,n2,cause,other) in enumerate(FAMILIES[split]):
        prefix=str(i)+":"
        add(prefix+"time","temporal",
            (f"{a} kom før {b}. {b} kom før {c}.",
             f"{b} kom før {a}. {a} kom før {c}."),
            "Hvem kom først?",(a,b),(0,1))
        add(prefix+"deduction","deduction",
            (f"Alle i gruppe R har adgang. {a} er i gruppe R. {b} er ikke i gruppe R. Ingen utenfor gruppen har adgang.",
             f"Alle i gruppe R har adgang. {b} er i gruppe R. {a} er ikke i gruppe R. Ingen utenfor gruppen har adgang."),
            "Hvem har adgang?",(a,b),(0,1))
        add(prefix+"grammar","grammar",
            (f"Det nye {n1} ble vist frem.",f"Den nye {n2} ble vist frem."),
            "Hvilket grammatisk kjønn har substantivet i setningen?",
            ("Intetkjønn","Felleskjønn"),(0,1))
        add(prefix+"cause","causality",
            (f"I et tenkt forsøk ble bare {cause} endret. Alle andre forhold, også {other}, var like. Resultatet endret seg.",
             f"I et tenkt forsøk ble både {cause} og {other} endret samtidig. Resultatet endret seg."),
            "Kan effekten av den første faktoren isoleres ved denne sammenligningen?",
            ("Ja, den andre faktoren er holdt fast","Nei, faktorene ble endret samtidig"),(0,1))
    # Include previous contrast skills to avoid narrowing the curriculum.
    return original_pairs(split)+result

def tasks(split):
    return [t for p in pairs(split) for t in p["tasks"]]

def audit():
    seen=set()
    texts=set()
    inventory={}
    for split in ("train","validation","test"):
        ps=pairs(split)
        for p in ps:
            a,b=p["tasks"]
            if (p["id"] in seen or a["text"]==b["text"] or a["options"]!=b["options"]
                    or a["question"]!=b["question"] or {a["correct"],b["correct"]}!={0,1}):
                raise ValueError("Invalid pair")
            seen.add(p["id"])
            for t in (a,b):
                if t["text"] in texts:
                    raise ValueError("Duplicate passage")
                texts.add(t["text"])
        inventory[split]=dict(pairs=len(ps),tasks=2*len(ps),
            kinds=dict(sorted(Counter(p["kind"] for p in ps).items())))
    return inventory
