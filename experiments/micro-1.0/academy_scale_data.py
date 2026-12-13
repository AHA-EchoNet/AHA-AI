"""Academy 10.0: synthetic contrasts with disjoint template families and entity inventories."""
from collections import Counter

# Separate entity/noun inventories, independent of all model results.
GROUPS={
 "train":(
 ("Alma","Bendik","huset","bilen","regn","vind"),
 ("Cecilie","Dag","bordet","stolen","lys","varme"),
 ("Edda","Frode","skapet","døren","vann","jord"),
 ("Gerd","Hugo","vinduet","porten","frost","snø"),
 ("Inga","Joakim","taket","veggen","lyd","støy"),
 ("Kaja","Ludvig","gulvet","trappen","sol","skygge"),
 ("Maren","Noah","skipet","båten","salt","sukker"),
 ("Oda","Pål","toget","bussen","fukt","kulde"),
 ("Ragna","Steinar","treet","blomsten","trykk","temperatur"),
 ("Tuva","Ulrik","eplet","pæren","luft","oksygen"),
 ("Vilde","Wilhelm","brevet","boken","mengde","tid"),
 ("Ylva","Ådne","arket","pennen","hastighet","avstand"),
 ("Anja","Bjarne","skapet","kurven","kalk","sand"),
 ("Celine","Didrik","glassfatet","skålen","tørke","vanning"),
 ("Erle","Filip","teppet","matten","energi","effekt"),
 ("Gry","Halvor","heftet","mappen","konsentrasjon","volum"),
 ),
 "validation":(
 ("Iben","Jarle","speilet","lampen","dugg","lufting"),
 ("Kine","Leif","bildet","rammen","is","avkjøling"),
 ("Mie","Nikolai","settet","posen","syre","base"),
 ("Oline","Petter","lokket","krukken","gjødsel","kompost"),
 ("Runa","Sverre","skiltet","plakaten","friksjon","masse"),
 ("Tora","Vetle","smykket","ringen","belastning","hvile"),
 ("Wenche","Yngve","nettet","snoren","strøm","spenning"),
 ("Åse","Birk","rommet","hallen","metan","nitrogen"),
 ),
 "test":(
 ("Aksel","Beate","smykkeskrinet","lenken","måling","kalibrering"),
 ("Cato","Dina","kartet","globusen","nedbør","fordamping"),
 ("Eirik","Frida","sverdet","skjeden","olje","såpe"),
 ("Gunnar","Hanne","fjæret","viften","farge","kontrast"),
 ("Isak","Juni","uret","klokken","puls","søvn"),
 ("Knut","Linn","beltet","vesken","protein","fiber"),
 ("Magnus","Nina","fatet","tallerkenen","korn","mel"),
 ("Olav","Pia","skuret","hytten","vekst","næring"),
 )}
# Replace the awkward neuter fjæret with a standard noun.
GROUPS["test"]=tuple((a,b,"hjulet" if n=="fjæret" else n,m,x,y)
                     for a,b,n,m,x,y in GROUPS["test"])
TEMPLATES={"train":(0,1,2,3),"validation":(4,),"test":(5,)}
SKILLS=("temporal","deduction","grammar","causality","negation","scope")

def patterns(a,b,n,m,x,y,k):
    # A tuple of (skill, question, alternatives, passage with answer 0, passage with answer 1).
    temporal=(
      ("Hvem var tidligst?",f"{a} kom før {b}.",f"{b} kom før {a}."),
      ("Hvem kom sist?",f"{b} ankom først, deretter {a}.",f"{a} ankom først, deretter {b}."),
      ("Hvem startet først?",f"{a} begynte klokken ni. {b} begynte klokken ti.",f"{b} begynte klokken ni. {a} begynte klokken ti."),
      ("Hvem avsluttet først?",f"Da {b} avsluttet, var {a} allerede ferdig.",f"Da {a} avsluttet, var {b} allerede ferdig."),
      ("Hvem hadde allerede reist?",f"{a} hadde dratt da {b} kom til avgangen.",f"{b} hadde dratt da {a} kom til avgangen."),
      ("Hvem gjorde det først?",f"Før {b} rakk å svare, hadde {a} svart.",f"Før {a} rakk å svare, hadde {b} svart."),
    )[k]
    deduction=(
      ("Hvem får adgang?",f"Alle med kort får adgang. {a} har kort. {b} har ikke kort. Ingen andre får adgang.",f"Alle med kort får adgang. {b} har kort. {a} har ikke kort. Ingen andre får adgang."),
      ("Hvem tilhører laget?",f"Bare spillere med grønn drakt er på laget. {a} har grønn drakt. {b} har rød drakt. Alle grønne drakter tilhører laget.",f"Bare spillere med grønn drakt er på laget. {b} har grønn drakt. {a} har rød drakt. Alle grønne drakter tilhører laget."),
      ("Hvem skal til rom R?",f"Alle deltakere med lapp 1 går til R, alle med lapp 2 til S. {a} fikk 1 og {b} fikk 2.",f"Alle deltakere med lapp 1 går til R, alle med lapp 2 til S. {b} fikk 1 og {a} fikk 2."),
      ("Hvem er med i utvalget?",f"Utvalget består av alle som leverte skjemaet, og ingen andre. {a} leverte. {b} lot være.",f"Utvalget består av alle som leverte skjemaet, og ingen andre. {b} leverte. {a} lot være."),
      ("Hvem oppfyller kravet?",f"Godkjent prøve er både nødvendig og tilstrekkelig. Prøven til {a} ble godkjent, den til {b} ble avslått.",f"Godkjent prøve er både nødvendig og tilstrekkelig. Prøven til {b} ble godkjent, den til {a} ble avslått."),
      ("Hvem blir innkalt?",f"Innkalling sendes til nøyaktig dem som har registrert seg. {b} står ikke i registeret, mens {a} står der.",f"Innkalling sendes til nøyaktig dem som har registrert seg. {a} står ikke i registeret, mens {b} står der."),
    )[k]
    grammar=(
      ("Hvilken form passer?",("rødt","rød"),f"{a} så at {n} var ___.",f"{a} så at {m} var ___."),
      ("Hvilken form passer?",("stort","stor"),f"{b} syntes at {n} var ___.",f"{b} syntes at {m} var ___."),
      ("Hvilken form passer?",("nytt","ny"),f"{a} fortalte at {n} var ___.",f"{a} fortalte at {m} var ___."),
      ("Hvilken form passer?",("gammelt","gammel"),f"{b} oppdaget at {n} var ___.",f"{b} oppdaget at {m} var ___."),
      ("Velg riktig bøyning.",("fint","fin"),f"Etterpå sa {a} at {n} var ___.",f"Etterpå sa {a} at {m} var ___."),
      ("Velg riktig bøyning.",("lite","liten"),f"Ved første øyekast virket {n} ___ for {b}.",f"Ved første øyekast virket {m} ___ for {b}."),
    )[k]
    causality=(
      (f"Bare {x} ble endret i forsøket; {y} og alle andre faktorer var like.",f"Både {x} og {y} ble endret i forsøket."),
      (f"Gruppene var like, bortsett fra {x}. {y} var konstant.",f"Gruppene hadde ulik {x} og ulik {y}."),
      (f"Forskerne varierte {x} mens de holdt {y} og resten fast.",f"Forskerne varierte både {x} og {y} samtidig."),
      (f"To ellers identiske prøver skilte seg bare i {x}.",f"To prøver skilte seg i både {x} og {y}."),
      (f"Den eneste forskjellen mellom målingene var {x}; også {y} var lik.",f"Mellom målingene ble {x} justert sammen med {y}."),
      (f"Forsøket ble gjentatt under uendrede betingelser med unntak av {x}.",f"Ved gjentakelsen var verken {x} eller {y} som før."),
    )[k]
    negation=(
      (f"Fikk {a} beskjeden?",f"{a} mottok beskjeden.",f"{a} mottok ikke beskjeden."),
      (f"Kom {b} til timen?",f"{b} møtte opp til timen.",f"{b} uteble fra timen."),
      (f"Kjøpte {a} varen?",f"{a} betalte og tok med seg varen.",f"{a} bestemte seg for å la varen ligge uten å kjøpe den."),
      (f"Ble søknaden til {b} godkjent?",f"Søknaden til {b} ble innvilget.",f"Søknaden til {b} ble avslått."),
      (f"Fikk {a} lov til å bli?",f"De tillot {a} å bli værende.",f"De ba {a} om å gå og forbød videre opphold."),
      (f"Fullførte {b} oppgaven?",f"{b} gjorde ferdig alle delene av oppgaven.",f"{b} gav opp før siste del var gjort."),
    )[k]
    scope=(
      (f"Omfatter regelen {a}?",f"Regelen gjelder {a} og {b}.",f"Regelen gjelder {b}, men ikke {a}."),
      (f"Må {b} møte?",f"Alle må møte, også {b}. {a} må også møte.",f"Alle unntatt {b} må møte. {a} må møte."),
      (f"Gjelder kravet {a}?",f"Både {a} og {b} er omfattet av kravet.",f"Bare {b} er omfattet; {a} er fritatt."),
      (f"Er {b} inkludert?",f"Ordningen inkluderer {a} så vel som {b}.",f"Ordningen inkluderer {a}, men utelater {b}."),
      (f"Er {a} berettiget?",f"Retten gjelder uten unntak for både {b} og {a}.",f"{b} har rettigheten, mens {a} uttrykkelig er unntatt."),
      (f"Er {b} omfattet av forbudet?",f"Forbudet omfatter alle i gruppen, deriblant {a} og {b}.",f"Forbudet omfatter gruppen med ett unntak, nemlig {b}. {a} omfattes."),
    )[k]
    yield "temporal",temporal[0],(a,b),temporal[1],temporal[2]
    yield "deduction",deduction[0],(a,b),deduction[1],deduction[2]
    yield "grammar",grammar[0],grammar[1],grammar[2],grammar[3]
    yield "causality",f"Kan effekten av {x} isoleres fra andre faktorer?",("Ja","Nei"),*causality
    yield "negation",negation[0],("Ja","Nei"),negation[1],negation[2]
    yield "scope",scope[0],("Ja","Nei"),scope[1],scope[2]

def pairs(split):
    result=[]
    for i,group in enumerate(GROUPS[split]):
        for k in TEMPLATES[split]:
            for skill,q,options,a,b in patterns(*group,k):
                # Alternate canonical option order; labels are never input features.
                flip=(i+k)%2
                opts=list(reversed(options)) if flip else list(options)
                pid=f"scale:{split}:{i}:{k}:{skill}"
                result.append(dict(id=pid,kind=skill,template=k,tasks=[
                    dict(id=pid+":"+str(j),pair_id=pid,kind=skill,text=text,question=q,
                         options=opts.copy(),correct=j^flip)
                    for j,text in enumerate((a,b))]))
    return result

def flatten(ps):
    return [t for p in ps for t in p["tasks"]]

def audit():
    inventory={}
    all_text=set()
    for split in GROUPS:
        ps=pairs(split)
        for p in ps:
            a,b=p["tasks"]
            if a["options"]!=b["options"] or a["question"]!=b["question"] or {a["correct"],b["correct"]}!={0,1}:
                raise ValueError("Invalid contrast")
            for t in (a,b):
                key=t["text"].casefold()
                if key in all_text:
                    raise ValueError("Repeated passage")
                all_text.add(key)
        inventory[split]=dict(pairs=len(ps),tasks=len(ps)*2,
            skills=dict(sorted(Counter(p["kind"] for p in ps).items())),
            templates=list(TEMPLATES[split]))
    return inventory
