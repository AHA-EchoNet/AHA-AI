"""Frozen authored transfer challenge; never supplied to the training loop."""
from collections import Counter
from academy_extended_pairs import tasks as earlier_tasks

# Each row: ID, domain, question, two options, two distinct passages.
CASES=(
 ("arrival","temporal","Hvem var først fremme?",("Ragnhild","Tobias"),
  "Tobias ankom en halvtime etter Ragnhild.","Ragnhild ankom en halvtime etter Tobias."),
 ("departure","temporal","Hva skjedde først?",("Møtet","Konserten"),
  "Konserten begynte da møtet allerede var avsluttet.","Møtet begynte da konserten allerede var avsluttet."),
 ("sequence","temporal","Hvilken aktivitet var tidligst?",("Frokost","Tur"),
  "Etter frokost dro vi på tur. Så spiste vi middag.","Etter turen spiste vi frokost. Så spiste vi middag."),
 ("permit","deduction","Hvem kan låse opp boden?",("Hedda","Siv"),
  "Bare den som har nøkkelen kan åpne boden. Hedda har nøkkelen, Siv har den ikke. Nøkkelen virker.",
  "Bare den som har nøkkelen kan åpne boden. Siv har nøkkelen, Hedda har den ikke. Nøkkelen virker."),
 ("shape","deduction","Hvilken figur må ha fire sider?",("Figur X","Figur Y"),
  "Alle kvadrater har fire sider. Figur X er et kvadrat. Figur Y er en sirkel.",
  "Alle kvadrater har fire sider. Figur Y er et kvadrat. Figur X er en sirkel."),
 ("route","deduction","Hvem skal gå til hallen?",("Ester","Rolf"),
  "Alle med grønt kort skal til hallen, alle med rødt kort skal til gården. Ester fikk grønt kort og Rolf rødt.",
  "Alle med grønt kort skal til hallen, alle med rødt kort skal til gården. Rolf fikk grønt kort og Ester rødt."),
 ("agreement","grammar","Hvilken form fullfører setningen?",("åpent","åpen"),
  "Vinduet stod helt ___.","Døren stod helt ___."),
 ("number","grammar","Hvilken form fullfører setningen?",("små","liten"),
  "To hunder var ___.","En hund var ___."),
 ("verb","grammar","Hvilken form fullfører setningen?",("reise","reist"),
  "Vi skal ___ hjem.","Vi har ___ hjem."),
 ("light","causality","Hvilken vurdering er best?",("Lysmengden er den eneste endrede faktoren","Effekten av lysmengden kan ikke isoleres"),
  "To ellers identiske planter får likt vann og samme temperatur. Bare lyset varierer. Veksten blir ulik.",
  "To planter får forskjellig lys og vann. Temperaturen er lik. Veksten blir ulik."),
 ("sound","causality","Kan lydnivåets effekt isoleres i det beskrevne forsøket?",("Ja","Nei"),
  "Begge grupper leser samme tekst i samme romtype, med lik tid og lys. Bare lydnivået varierer.",
  "Gruppene leser samme tekst, men lydnivået og tiden de får, varierer."),
 ("confound","causality","Er det grunnlag for å skille virkningen av den nye metoden fra øvingstiden i forsøket?",("Ja","Nei"),
  "To ellers like forsøksgrupper øver like lenge. Kun den ene bruker den nye metoden.",
  "Gruppen med den nye metoden øver også dobbelt så lenge som den andre."),
 ("delivery","negation","Ble pakken levert?",("Ja","Nei"),
  "Budet satte pakken utenfor døren før klokken fem.","Budet klarte ikke å levere pakken før det dro tilbake med den."),
 ("permission","negation","Har Elin lov til å gå inn?",("Ja","Nei"),
  "Vakten sa uttrykkelig at Elin kunne gå inn.","Vakten nektet Elin adgang."),
 ("purchase","negation","Kjøpte hun billetten?",("Ja","Nei"),
  "Hun betalte for billetten og fikk kvittering.","Hun vurderte å kjøpe billetten, men lot være."),
 ("library","scope","Gjelder begrensningen også for barn?",("Ja","Nei"),
  "Ingen besøkende, heller ikke barn, får bruke heisen i dag.",
  "Bare voksne besøkende må bruke trappen. Barn er uttrykkelig unntatt."),
 ("rule","scope","Er onsdag omfattet av regelen?",("Ja","Nei"),
  "Regelen gjelder fra mandag til fredag, begge dager medregnet.",
  "Regelen gjelder bare mandager og fredager."),
 ("membership","scope","Er gjestene omfattet av kravet?",("Ja","Nei"),
  "Kravet om navneskilt gjelder både medlemmer og gjester.",
  "Kravet om navneskilt gjelder medlemmer, men ikke gjester."),
 ("bark","semantic","Hva betyr ordet bark her?",("Ytterlag på tre","Båttype"),
  "Han skar et mønster i treets bark.","En tremastet bark lå ved kai."),
 ("pipe","semantic","Hva betyr ordet pipe her?",("Rør for røyk","Tobakksredskap"),
  "Feieren undersøkte husets pipe.","Mannen puttet tobakk i sin pipe."),
 ("root","semantic","Hva betyr ordet ledd her?",("Del av kroppen","Del av en setning"),
  "Legen undersøkte et hovent ledd i hånden.","Eleven flyttet et ledd i setningen."),
)

def pairs():
    rows=[]
    for key,kind,q,opts,a,b in CASES:
        pid="transfer:"+key
        rows.append(dict(id=pid,kind=kind,tasks=[
            dict(id=pid+":"+str(i),pair_id=pid,kind=kind,text=text,
                 question=q,options=list(opts),correct=i)
            for i,text in enumerate((a,b))]))
    return rows

def tasks():
    return [t for p in pairs() for t in p["tasks"]]

def audit():
    ps=pairs()
    old={t["text"].strip().casefold() for s in ("train","validation","test") for t in earlier_tasks(s)}
    seen=set()
    ids=set()
    for p in ps:
        a,b=p["tasks"]
        if a["options"]!=b["options"] or a["question"]!=b["question"] or {a["correct"],b["correct"]}!={0,1}:
            raise ValueError("Invalid contrast pair")
        if p["id"] in ids:
            raise ValueError("Duplicate pair")
        ids.add(p["id"])
        for t in (a,b):
            text=t["text"].strip().casefold()
            if text in seen or text in old:
                raise ValueError("Exact passage duplication")
            seen.add(text)
    return dict(pairs=len(ps),tasks=len(seen),kinds=dict(sorted(Counter(p["kind"] for p in ps).items())),
                exact_prior_passage_overlap=0)
