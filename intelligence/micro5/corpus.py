"""Original synthetic Norwegian material. Labels 0 = Ja, 1 = Nei."""
import random
from transfer.run import blocks
from retention.run import tests
from semantic import study

PEOPLE="Alma Eirik Mette Viljar Kaja Arnfinn Eira Tobias Hilde Even Sissel Oskar Nora Malte Vilde Rune".split()
HELD="Yngve Gunvor Leander Thea Jorunn Amund Frida Bård".split()
ACTIONS=[("filmet","filmet"),("tegnet","tegnet"),("fotograferte","fotografert"),("intervjuet","intervjuet"),
         ("hentet","hentet"),("besøkte","besøkt")]
NEW=[("portretterte","portrettert"),("skisserte","skissert"),("observerte","observert"),("malte","malt")]
TOPICS=("actor","evidence","order","place")


def pairs(test=False):
    names=HELD if test else PEOPLE
    for i,a in enumerate(names):
        b,c=names[(i+3)%len(names)],names[(i+5)%len(names)]
        for j,(v,p) in enumerate(NEW if test else ACTIONS):
            loc=("ved siden av" if test else ("hos","bak","i nærheten av")[(i+j)%3])
            for x,y in ((a,b),(b,a)):
                lead="I helgen" if test else ("I går","På tirsdag")[(i+j)%2]
                def event(actor,target):
                    if test:
                        return f"{lead} ble {target} {p} av {actor} {loc} {c}."
                    if (i+j)%2:
                        return f"{target} ble {p} av {actor} {loc} {c}."
                    return f"{lead} {v} {actor} {target} {loc} {c}."
                yield "actor",event(x,y),event(y,x),f"Var det {x} som {v}?",True
                connector="etter" if test else "før"
                text=f"{y} ble {p}"
                yield "evidence",f"{text} av {x} {loc} {c}.",f"{text} {connector} {x} {loc} {c}.","Er det oppgitt hvem som utførte handlingen?",True
                infinitive=("lese","synge","løpe","spise","danse","skrive")[j]
                q=f"Begynte {x} før {y}?"
                if test:
                    yield "order",f"Da {y} begynte å {infinitive}, var {x} allerede i gang.",f"Da {x} begynte å {infinitive}, var {y} allerede i gang.",q,True
                else:
                    yield "order",f"{x} begynte å {infinitive} før {y}.",f"{x} begynte å {infinitive} etter {y}.",q,True
                yield "place",f"{x} {v} {y} {loc} {c}.",f"{c} {v} {y} {loc} {x}.",f"Var det {c} som {v}?",False


def expand(row):
    _,a,b,q,yes=row
    return [(a+" "+q,int(not yes)),(b+" "+q,int(yes))]


def prose():
    # Independent short passages and complementary questions.
    for s,a,b in [
        ("Liv ventet bare på toget, ikke på drosje.","Ventet Liv på toget?","Ventet Liv på en drosje?"),
        ("Det var Laila som tok bildet. Pål sto bak henne.","Tok Laila bildet?","Tok Pål bildet?"),
        ("Alle stolene var tomme da døren gikk opp.","Var det ledige stoler?","Var alle stolene opptatt?"),
        ("Inga mistet votten, men fant den igjen i trappen.","Fant Inga votten igjen?","Er votten fremdeles borte?"),
        ("Sara nådde kaia da båten allerede hadde lagt fra land.","Hadde båten reist?","Rakk Sara båten?"),
        ("Ingen i koret sang alene den kvelden.","Lot alle være å synge solo?","Sang noen solo?"),
        ("To kopper sto på bordet. Ane fjernet bare den ene.","Sto én kopp igjen?","Fjernet Ane begge koppene?"),
        ("Under konserten ble Morten fotografert. Fotografen er ukjent.","Ble Morten fotografert?","Er fotografen navngitt?"),
        ("Ola lånte en sykkel av Dina og leverte den tilbake.","Fikk Dina sykkelen tilbake?","Beholdt Ola sykkelen?"),
        ("Vinden stilnet først etter at regnet ga seg.","Sluttet det å regne først?","Stilnet vinden først?"),
        ("På kjøkkenet hos Erik var det Liv som bakte brødet alene.","Bakte Liv brødet?","Bakte Erik brødet?"),
        ("Grete sendte brevet uten å skrive navnet sitt.","Sendte Grete brevet?","Skrev Grete navnet sitt?")]:
        yield [(s+" "+a,0),(s+" "+b,1)]


def training():
    return [expand(row) for row in pairs()]


def schedule(seed):
    rng=random.Random(seed)
    fresh=training()
    replay=list(zip(*blocks()))
    for epoch in range(2):
        rng.shuffle(fresh)
        for i in range(0,len(fresh),8):
            batch=[item for pair in fresh[i:i+8] for item in pair]
            for j in range(2):
                pool=replay[(i//8+j)%3]
                k=rng.randrange(0,len(pool),4)
                batch.extend(pool[k:k+2])
            yield batch


def audit():
    tr=training()
    old={s for row in blocks() for s,y in row}|set(dict(study.training()))
    seen={}
    for pair in tr:
        assert sorted(y for s,y in pair)==[0,1]
        for s,y in pair:
            assert s not in seen and s not in old and s==s.strip() and "  " not in s
            seen[s]=y
    held=[expand(r) for r in pairs(True)]+list(prose())+tests()
    assert not ((set(seen)|old)&{s for bank in held for s,y in bank})
    return len(seen)
