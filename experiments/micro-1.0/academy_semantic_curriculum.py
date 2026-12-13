"""Authored lexical sense contrasts with lexeme-disjoint evaluation.
All examples are synthetic. The support examples are not dictionary quotations.
"""
from collections import Counter
from copy import deepcopy

# word, meaning A, meaning B, four examples per meaning (first is support).
BANK={
"train":(
("blad","Tidsskrift","Del av plante",
 ("Hun kjøpte et blad i kiosken.","Han leste et blad på toget.","Et blad om hagebruk lå på bordet.","Biblioteket abonnerte på et blad."),
 ("Et blad falt fra treet.","Et blad på rosen var gult.","Larven spiste et blad.","Hun plukket et blad fra planten.")),
("krone","Hodepryd","Myntenhet",
 ("Dronningen bar en krone.","Kongen tok av sin krone.","En krone av gull prydet hodet.","På hodet hadde herskeren en krone."),
 ("Bollen kostet en krone.","Hun fant en krone i lomma.","Han manglet en krone til billetten.","En krone ble lagt i sparebøssen.")),
("bank","Finansinstitusjon","Slag eller banking",
 ("Hun satte pengene i en bank.","Han tok opp lån i en bank.","En bank tilbød en sparekonto.","Hun besøkte en bank for å ordne økonomien."),
 ("Et bank på døren vekket ham.","Hun hørte et forsiktig bank.","Et kraftig bank lød fra veggen.","Et bank i bordet avbrøt samtalen.")),
("mål","Scoring","Hensikt",
 ("Spissen scoret et mål.","Laget vant med ett mål.","Et mål i siste minutt avgjorde kampen.","Dommeren godkjente et mål."),
 ("Et mål med kurset var å lære å sy.","Hun satte seg et mål for året.","Prosjektets mål var mindre svinn.","Han arbeidet mot et mål om bedre helse.")),
("mus","Dyr","Dataverktøy",
 ("En mus sprang inn i hullet.","Katten jaget en mus.","En mus spiste litt ost.","Hun så en mus under trappen."),
 ("Han klikket med en mus.","En trådløs mus lå ved tastaturet.","Hun flyttet pekeren med en mus.","Datamaskinen fikk en ny mus.")),
("rot","Plantedel","Uorden",
 ("En rot vokste ned i jorden.","Gartneren undersøkte en rot.","En rot tok opp vann.","En rot stakk ut av potten."),
 ("Det var rot på skrivebordet.","Hun ryddet opp i alt rot.","Rommet var fullt av rot.","Han fant bare rot i skuffen.")),
("kost","Børste til feiing","Mat eller kosthold",
 ("Han feide gulvet med en kost.","En kost stod ved feiebrettet.","Hun brukte en kost på gårdsplassen.","Støvet ble samlet med en kost."),
 ("Legen anbefalte variert kost.","De fikk næringsrik kost på turen.","Sykdommen krevde tilpasset kost.","Han spiste lett kost etter operasjonen.")),
("bue","Bøyd form","Skytevåpen for piler",
 ("Broen dannet en bue over elven.","Veien gikk i en slak bue.","Hun tegnet en bue på papiret.","Regnbuen dannet en lysende bue."),
 ("Hun spente en bue før hun skjøt pilen.","Bueskytteren fikk en ny bue.","Han slapp strengen på sin bue.","Pilen ble skutt med en bue.")),
("hane","Hannfugl","Kran",
 ("En hane gol ved daggry.","Hønsene fulgte en hane.","En hane strakte halsen.","Bonden hørte en hane i tunet."),
 ("Hun skrudde igjen en hane på røret.","En hane på tanken lakk.","Han åpnet en hane for å tappe vann.","Rørleggeren skiftet en defekt hane.")),
("skål","Beholder","Drikkehilsen",
 ("Hun fylte en skål med bær.","En skål med suppe stod på bordet.","Han vasket en skål etter maten.","Nøttene lå i en liten skål."),
 ("De utbrakte en skål for jubilanten.","En skål innledet middagen.","Hun foreslo en skål for vennskapet.","Gjestene hevet glassene til en skål.")),
("kurs","Opplæring","Retning",
 ("Hun meldte seg på et kurs i fransk.","Et kurs i keramikk varte en uke.","Han tok et kurs i førstehjelp.","Læreren holdt et kurs i skriving."),
 ("Skipet endret kurs mot nord.","Flyet holdt stø kurs.","Kapteinen la om kurs.","Båten satte kurs mot havnen.")),
("bro","Byggverk over et hinder","Tannerstatning",
 ("En bro førte over elven.","Bilen kjørte over en bro.","Ingeniøren tegnet en ny bro.","De gikk til fots over en bro."),
 ("Tannlegen festet en bro i munnen.","En bro erstattet den manglende tannen.","Hun fikk en bro mellom to tenner.","Tannlegen justerte pasientens bro.")),
),
"validation":(
("fot","Kroppsdel","Lengdemål",
 ("Hun skadet en fot på turen.","En fot var hoven.","Han masserte en vond fot.","Sokken satt tett rundt hennes fot."),
 ("Båten var tjue fot lang.","Høyden var seks fot.","Bordet målte tre fot.","Tauet var ti fot langt.")),
("linje","Strek","Tekstrad",
 ("Han tegnet en linje på kartet.","En rett linje delte arket.","Hun trakk en linje mellom punktene.","Kunstneren malte en blå linje."),
 ("Hun leste en linje i diktet.","En linje i brevet var uleselig.","Han strøk en linje fra avsnittet.","Eleven skrev en ny linje i teksten.")),
("bølge","Bevegelse i vann","Utvikling med mange hendelser",
 ("En bølge slo mot stranden.","Surferen red på en bølge.","En bølge fylte båten med vann.","En stor bølge brøt ved moloen."),
 ("En bølge av oppsigelser rammet bransjen.","En bølge av protester fulgte vedtaket.","En ny bølge av konkurser kom om høsten.","Byen opplevde en bølge av innflytting.")),
("stjerne","Himmellegeme","Berømt person",
 ("En stjerne lyste på himmelen.","Astronomen studerte en fjern stjerne.","En stjerne var synlig før soloppgang.","Teleskopet fanget lyset fra en stjerne."),
 ("Hun ble en stjerne på film.","En stjerne fra scenen besøkte festivalen.","Publikum jublet for en stjerne i fotball.","Han var en stjerne i musikkbransjen.")),
),
"test":(
("fjær","Del av fjærdrakt","Elastisk mekanisme",
 ("Fuglen mistet en fjær.","Hun fant en fjær fra en due.","En fjær løsnet fra vingen.","Dunen lå sammen med en fjær."),
 ("En fjær holdt mekanismen på plass.","Urmakeren byttet en fjær i klokken.","En fjær presset delen tilbake.","En fjær i apparatet brakk.")),
("nett","Fiskeredskap","Internett",
 ("Fiskeren kastet et nett i sjøen.","De dro fisk opp i et nett.","Et nett fanget sild.","Fiskeren reparerte et revnet nett."),
 ("Hun bestilte varen på nett.","Avisen ble lest på nett.","Han betalte regningen på nett.","Kurset ble tilbudt på nett.")),
("tang","Verktøy","Havplante",
 ("Han grep mutteren med en tang.","Hun klippet tråden med en tang.","Mekanikeren hentet en tang.","En tang holdt metallstykket fast."),
 ("Bølgene skylte tang opp på stranden.","Hun fant tang i fjæra.","Fisken svømte mellom steiner og tang.","Det vokste tang langs kysten.")),
("pære","Frukt","Lyspære",
 ("Hun spiste en moden pære.","En pære ble skåret i båter.","Han plukket en pære fra frukttreet.","Hun la en pære i matpakken."),
 ("Hun skrudde en ny pære i lampen.","En pære i taklyset sluttet å virke.","Han kjøpte en pære til leselampen.","Elektrikeren skiftet en defekt pære.")),
("pipe","Rør for røyk","Tobakksredskap",
 ("Feieren undersøkte husets pipe.","Røyken steg opp gjennom en pipe.","Taket hadde en murt pipe.","En pipe førte røyken ut av huset."),
 ("Han puttet tobakk i sin pipe.","Mannen tente en pipe.","En pipe lå ved tobakksposen.","Hun tok en pipe ut av tobakkskrinet.")),
("ledd","Del av kroppen","Del av en setning",
 ("Legen undersøkte et hovent ledd.","Et ledd i hånden gjorde vondt.","Betennelsen rammet et ledd i foten.","Fysioterapeuten bøyde et stivt ledd."),
 ("Eleven flyttet et ledd i setningen.","Et ledd i setningen var subjekt.","Læreren understreket et ledd i setningen.","Setningen fikk et nytt ledd.")),
)}

def pairs(split,*,support=True):
    out=[]
    for word,a,b,ex_a,ex_b in BANK[split]:
        for i in range(1,4):
            # The support belongs to the question, not the query passage.
            q=f"Hva betyr ordet «{word}» i teksten?"
            if support:
                q=f"Eksempel 1: {ex_a[0]} Betydning: {a}. Eksempel 2: {ex_b[0]} Betydning: {b}. "+q
            flip=i%2
            opts=[b,a] if flip else [a,b]
            pid=f"semantic101:{split}:{word}:{i}"
            out.append(dict(id=pid,kind="semantic",word=word,tasks=[
                dict(id=pid+":"+str(j),pair_id=pid,kind="semantic",text=text,
                     question=q,options=opts.copy(),correct=j^flip)
                for j,text in enumerate((ex_a[i],ex_b[i]))]))
    return out

def audit():
    words=set()
    texts=set()
    result={}
    for split,rows in BANK.items():
        for word,a,b,aa,bb in rows:
            if word in words or a==b or len(aa)!=4 or len(bb)!=4:
                raise ValueError("Invalid lexeme")
            words.add(word)
            for text in (*aa,*bb):
                if text.casefold() in texts:
                    raise ValueError("Repeated support or query")
                texts.add(text.casefold())
        ps=pairs(split)
        for p in ps:
            a,b=p["tasks"]
            if a["question"]!=b["question"] or a["options"]!=b["options"] or {a["correct"],b["correct"]}!={0,1}:
                raise ValueError("Invalid pair")
        result[split]=dict(lexemes=len(rows),support_examples=2*len(rows),
                           pairs=len(ps),tasks=2*len(ps))
    return result

def strip_support(ps):
    result=deepcopy(ps)
    for p in result:
        for t in p["tasks"]:
            t["question"]=f"Hva betyr ordet «{p['word']}» i teksten?"
    return result
