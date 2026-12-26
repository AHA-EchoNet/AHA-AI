"""Original synthetic reasoning exercises; topic families are split before training."""
from itertools import permutations
from collections import Counter

# Each family supplies distinct groups, action and additional possible factor.
FAMILIES={
 "train":(
  ("kor","sang","stemmetrening","notelesing"),("verksted","møtte","veiledning","øving"),
  ("hage","arbeidet","vann","lys"),("bibliotek","leste","lesing","samtaler"),
  ("teater","øvde","instruksjon","erfaring"),("kjøkken","deltok","oppskrift","planlegging"),
  ("fotoklubb","deltok","teknikk","observasjon"),("sykurs","møtte","demonstrasjon","trening"),
 ),
 "validation":(("musikkurs","spilte","lytting","repetisjon"),("språkkurs","deltok","dialog","skriving")),
 "test":(("roklubb","rodde","koordinasjon","styrke"),("keramikkurs","møtte","modellering","tålmodighet"),
         ("kartkurs","deltok","orientering","måling")),
}
# Separate lexical senses, manually authored; held-out test words do not occur in training examples.
LEXICAL={
 "train":(
  ("blad","Hun bladde i et blad på toget.","Tidsskrift","Del av plante"),
  ("blad","Et grønt blad falt fra treet.","Del av plante","Tidsskrift"),
  ("krone","Kongen bar en krone.","Hodepryd","Myntenhet"),
  ("krone","Bollen kostet én krone.","Myntenhet","Hodepryd"),
  ("bank","Hun satte pengene i en bank.","Finansinstitusjon","Slag"),
  ("bank","Det lød et bank på døren.","Slag","Finansinstitusjon"),
  ("mål","Han scoret et mål i kampen.","Scoring","Hensikt"),
  ("mål","Målet med prosjektet var å spare tid.","Hensikt","Scoring"),
  ("mus","En mus sprang under skapet.","Dyr","Dataverktøy"),
  ("mus","Hun styrte pekeren med en mus.","Dataverktøy","Dyr"),
  ("rot","Plantens rot tok opp vann.","Plantedel","Uorden"),
  ("rot","Det var mye rot på skrivebordet.","Uorden","Plantedel"),
 ),
 "validation":(
  ("fot","Hun hadde vondt i en fot.","Kroppsdel","Lengdemål"),
  ("fot","Bordet var tre fot langt.","Lengdemål","Kroppsdel"),
  ("linje","Hun tegnet en rett linje.","Strek","Tekstrad"),
  ("linje","Hun leste en linje i diktet.","Tekstrad","Strek"),
 ),
 "test":(
  ("fjær","Fuglen mistet en fjær.","Del av fjærdrakt","Elastisk mekanisme"),
  ("fjær","En fjær holdt mekanismen på plass.","Elastisk mekanisme","Del av fjærdrakt"),
  ("nett","Fiskeren kastet ut et nett.","Fiskeredskap","Internett"),
  ("nett","Hun fant avisen på nett.","Internett","Fiskeredskap"),
  ("lås","Døren hadde en solid lås.","Lukkemekanisme","Hårlokk"),
  ("lås","Frisøren klippet en lås av håret.","Hårlokk","Lukkemekanisme"),
 )
}
# Avoid uncommon lexical senses that could make the answer key disputable.
LEXICAL["test"]=LEXICAL["test"][:4]+(
 ("tang","Han grep mutteren med en tang.","Verktøy","Havplante"),
 ("tang","Bølgene skylte tang opp på stranden.","Havplante","Verktøy"),
)

def tasks(split):
    out=[]
    def add(key,kind,text,question,options,correct,parts):
        out.append(dict(id=split+":"+key,kind=kind,text=text,question=question,
                         options=list(options),correct=correct,overlap_checks=list(parts)))
    for domain,action,a,b in FAMILIES[split]:
        # Same actors/time for contradiction, different actors for scope.
        for case,prior,new,correct in (
          ("same",f"Alle i {domain} gruppe 1 {action} mandag.",f"Alle i {domain} gruppe 1 {action} mandag.",0),
          ("conflict",f"Alle i {domain} gruppe 1 {action} mandag.",f"Minst én i {domain} gruppe 1 {action} ikke mandag.",1),
          ("scope",f"Alle i {domain} gruppe 1 {action} mandag.",f"Ingen i {domain} gruppe 2 {action} mandag.",2),
        ):
            add(domain+":"+case,"logic",prior+"\n"+new,"Hvordan forholder utsagnene seg?",
                ("Gjentakelse","Motsetning","Ulike grupper"),correct,(prior,new))
        for case,prior,new,correct in (
          ("extension",f"{a.capitalize()} kan bidra til fremgang i {domain}.",f"{b.capitalize()} kan også bidra til fremgang i {domain}.",0),
          ("restriction",f"Alle fikk bedre resultater i {domain}.",f"Bare deltakere som fikk {a} fikk bedre resultater i {domain}.",1),
          ("uncertainty",f"Resultatene i {domain} endret seg etter {a}.",f"Vi vet ikke om {b} var årsaken.",2),
        ):
            add(domain+":"+case,"revision",prior+"\n"+new,"Hvilken vurdering passer?",
                ("Et nytt mulig perspektiv","En avgrensning","Årsaken er uavklart"),correct,(prior,new))
    for i,(word,text,correct,wrong) in enumerate(LEXICAL[split]):
        add("lex:"+str(i),"semantic",text,"Hva betyr ordet "+word+" her?",
            (correct,wrong),0,(text,))
    return out

def variants(task):
    labels="ABC"[:len(task["options"])]
    for order in permutations(range(len(labels))):
        prompt=task["text"]+"\n"+task["question"]+"\n"+"\n".join(
            f"{label}: {task['options'][i]}" for label,i in zip(labels,order))+"\nSvar:"
        yield prompt,labels[order.index(task["correct"])]

def audit():
    splits={s:tasks(s) for s in FAMILIES}
    prompts={s:{p for t in ts for p,_ in variants(t)} for s,ts in splits.items()}
    for a,b in (("train","validation"),("train","test"),("validation","test")):
        if prompts[a]&prompts[b]:
            raise ValueError("Prompt overlap")
    for s,ts in splits.items():
        if len({t["id"] for t in ts})!=len(ts):
            raise ValueError("Duplicate tasks")
        for t in ts:
            counts=Counter(a for _,a in variants(t))
            if len(set(counts.values()))!=1:
                raise ValueError("Position imbalance")
    return {s:dict(tasks=len(ts),variants=len(prompts[s]),kinds=dict(Counter(t["kind"] for t in ts)))
            for s,ts in splits.items()}
