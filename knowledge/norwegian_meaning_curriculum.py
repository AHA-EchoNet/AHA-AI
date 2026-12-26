"""Synthetic meaning preservation exercises, not approved trainer records."""
from collections import Counter

# category, original, equivalent revision, meaning-changing revision
CASES = (
    ("negation","Hun avviste ikke forslaget.","Hun sa ikke nei til forslaget.","Hun avviste forslaget."),
    ("negation","Ingen av barna sov.","Alle barna var våkne.","Noen av barna sov."),
    ("modality","Det kan bli regn.","Det er mulig at det blir regn.","Det blir regn."),
    ("modality","Han må levere rapporten.","Han er nødt til å levere rapporten.","Han kan velge å levere rapporten."),
    ("quantity","Tre av fem svarte.","Av fem personer svarte tre.","Fem personer svarte."),
    ("quantity","Minst ti deltok.","Ti eller flere deltok.","Nøyaktig ti deltok."),
    ("time","Hun kom før møtet begynte.","Hun ankom før møtestart.","Hun kom etter møtestart."),
    ("time","Butikken åpner først på mandag.","Butikken åpner ikke før mandag.","Butikken åpner på søndag."),
    ("attribution","Legen mente at tiltaket kunne hjelpe.","Ifølge legen kunne tiltaket hjelpe.","Tiltaket hjalp."),
    ("attribution","Vitnet sa at bilen var blå.","Ifølge vitnet var bilen blå.","Det er bekreftet at bilen var blå."),
    ("causality","Veien ble stengt på grunn av flommen.","Flommen førte til at veien ble stengt.","Flommen oppstod fordi veien ble stengt."),
    ("causality","Hun gikk hjem fordi hun var sliten.","Trettheten var grunnen til at hun gikk hjem.","Hun ble sliten fordi hun gikk hjem."),
    ("contrast","Hun var kritisk, men ikke avvisende.","Hun uttrykte kritikk uten å avvise forslaget.","Hun avviste forslaget."),
    ("contrast","Han var uenig, men respekterte beslutningen.","Han respekterte beslutningen selv om han var uenig.","Han var enig i beslutningen."),
    ("degree","Hun var litt bekymret.","Hun følte en viss bekymring.","Hun var svært bekymret."),
    ("degree","Arbeidet var nesten ferdig.","Det gjenstod litt arbeid.","Arbeidet var helt ferdig."),
    ("scope","Ikke alle deltakerne svarte.","Minst én deltaker lot være å svare.","Ingen av deltakerne svarte."),
    ("scope","Bare Nora fikk invitasjonen.","Ingen andre enn Nora fikk invitasjonen.","Nora fikk også invitasjonen."),
    ("condition","Vi går ut hvis regnet stopper.","Dersom regnet stopper, går vi ut.","Vi går ut uansett vær."),
    ("condition","Du får adgang bare hvis du har billett.","Billett er en nødvendig betingelse for adgang.","Alle med billett er garantert adgang."),
    ("metaphor","Etter avslaget gikk luften ut av prosjektgruppen.","Prosjektgruppen mistet entusiasmen etter avslaget.","Prosjektgruppen fikk problemer med ventilasjonen."),
    ("metaphor","Hun bygde bro mellom de to uenige gruppene.","Hun bidro til å skape kontakt mellom gruppene.","Hun bygde en fysisk bro for gruppene."),
    ("idiom","Han holdt kortene tett til brystet under forhandlingene.","Han avslørte lite om sine egne planer under forhandlingene.","Han viste frem alle planene sine under forhandlingene."),
    ("idiom","Da feilen ble oppdaget, tok hun tyren ved hornene.","Da feilen ble oppdaget, tok hun tak i problemet.","Da feilen ble oppdaget, unngikk hun problemet."),
    ("implication","På spørsmål om alle hadde levert, svarte hun: To mangler fortsatt.","To av dem som skulle levere, hadde ennå ikke levert.","Alle hadde levert."),
    ("implication","Han sa at han ikke visste hvem som hadde skrevet brevet.","Han oppga at avsenderens identitet var ukjent for ham.","Han bekreftet at ingen hadde skrevet brevet."),
    ("literal_context","Bonden tok tak i hornene på tyren for å undersøke dyret.","Bonden grep fysisk om tyrens horn for å undersøke dyret.","Bonden løste et abstrakt problem uten å berøre dyret."),
    ("literal_context","Ingeniøren tegnet en bro over elven.","Ingeniøren tegnet et fysisk byggverk som skulle krysse elven.","Ingeniøren forsøkte å forsone to grupper."),
    ("irony","Etter tredje strømbrudd sa hun ironisk: For en pålitelig strømforsyning!","Hun uttrykte kritikk av strømforsyningens pålitelighet.","Hun roste strømforsyningens pålitelighet."),
    ("irony","Han sa sarkastisk om den ødelagte koppen: Den holdt jo lenge.","Han gjorde narr av koppens korte levetid.","Han mente oppriktig at koppen hadde vart lenge."),
    ("connotation","Anmelderen kalte rommet spartansk, men ikke ubehagelig.","Anmelderen beskrev rommet som enkelt uten å kalle det ubehagelig.","Anmelderen beskrev rommet som ubehagelig."),
    ("connotation","Hun beskrev forslaget som dristig, uten å ta stilling til om det var godt.","Hun mente forslaget var vågalt, men vurderte ikke kvaliteten.","Hun mente forslaget var godt."),
    ("emotion","Han sa at han var skuffet, men ikke sint.","Han uttrykte skuffelse uten å uttrykke sinne.","Han sa at han var rasende."),
    ("emotion","Hun gledet seg til reisen, men gruet seg til flyturen.","Hun hadde positive forventninger til reisen og negative til flyturen.","Hun gruet seg til hele reisen."),
    ("register","Vi ber Dem vennligst om å vente utenfor.","Vi ber deg om å vente utenfor.","Du kan komme inn nå."),
    ("register","Jeg stikker innom etter jobb.","Jeg kommer på et kort besøk etter arbeidstid.","Jeg kommer før arbeidstid."),
    ("association","Lukten av nybakt brød minnet henne om barndommen.","Brødlukten vekket minner om barndommen hos henne.","Brødlukten beviste at hun hadde hatt en lykkelig barndom."),
    ("association","Ordet vinter fikk ham til å tenke på mørke kvelder.","Han forbandt vinter med mørke kvelder.","Han sa at han mislikte vinteren."),
    ("argument","Hun støttet forslaget fordi det ville redusere ventetiden.","Kortere ventetid var hennes begrunnelse for å støtte forslaget.","Hun støttet forslaget til tross for at det ville øke ventetiden."),
    ("argument","Han avviste begrunnelsen, men støttet konklusjonen.","Han var enig i konklusjonen uten å godta argumentet.","Han avviste konklusjonen."),
    ("concession","Selv om tiltaket var dyrt, anbefalte utvalget det.","Utvalget anbefalte tiltaket til tross for kostnaden.","Utvalget frarådet tiltaket på grunn av kostnaden."),
    ("concession","Hun medga at kritikken var berettiget, men forsvarte beslutningen.","Hun godtok kritikken uten å trekke støtten til beslutningen.","Hun mente kritikken var grunnløs."),
    ("evidence","Undersøkelsen viste en sammenheng, men fastslo ingen årsak.","Undersøkelsen påviste samvariasjon uten å etablere årsakssammenheng.","Undersøkelsen beviste årsakssammenhengen."),
    ("evidence","Rapporten fant ingen dokumentasjon for påstanden.","Rapporten fant ikke belegg for påstanden.","Rapporten beviste at påstanden var usann."),
    ("rhetoric","Hun spurte retorisk: Hvem ønsker vel lengre køer?","Hun brukte et spørsmål for å uttrykke motstand mot lengre køer.","Hun ba om en liste over personer som ønsker lengre køer."),
    ("rhetoric","Taleren gjentok ordet ansvar for å understreke poenget.","Gjentakelsen skulle fremheve betydningen av ansvar.","Taleren gjentok ordet fordi han hadde glemt resten av talen."),
    ("symbolism","I fortellingen symboliserer den låste døren hovedpersonens ufrihet.","Den låste døren representerer hovedpersonens mangel på frihet.","Døren beviser at hovedpersonen sitter i fengsel."),
    ("symbolism","Forfatteren bruker våren som symbol på en ny begynnelse.","Våren representerer muligheten for å begynne på nytt.","Fortellingen må foregå i mars."),
    ("personification","Vinden hvisket mellom husene.","Vinden beskrives med en menneskelig handling.","En person hvisket mellom husene."),
    ("personification","Byen våknet langsomt til liv.","Byen fremstilles som om den kunne våkne.","Alle innbyggerne våknet samtidig."),
    ("foreshadowing","Den løse trappen nevnes tidlig og får betydning når den senere kollapser.","Den tidlige detaljen fungerer som et frempek mot kollapsen.","Trappen kollapser allerede første gang den nevnes."),
    ("foreshadowing","Fortelleren antyder en kommende konflikt uten å avsløre utfallet.","Leseren får et varsel om konflikten, men ikke løsningen.","Leseren får vite nøyaktig hvordan konflikten ender."),
    ("subtext","Hun svarte kort og så bort; teksten antyder ubehag uten å forklare hvorfor.","Atferden kan tyde på ubehag, men årsaken er ikke fastslått.","Teksten bekrefter at hun skjuler en forbrytelse."),
    ("subtext","Han sa at alt var bra, men hendene skalv.","Skjelvingen kan stå i kontrast til utsagnet hans.","Skjelvingen beviser at han lyver."),
    ("allegory","I fabelen representerer dyrenes strid en konflikt om makt.","Dyrenes konflikt uttrykker et mer overordnet tema om makt.","Fabelen dokumenterer en virkelig konflikt mellom dyr."),
    ("allegory","Reisen gjennom den oppdiktede skogen er uttrykkelig fremstilt som et bilde på personlig utvikling.","Skogreisen representerer en indre utviklingsprosess.","Teksten er en faktarapport om skogbruk."),
    ("repetition","Diktet gjentar ordet aldri for å fremheve en følelse av endelighet.","Gjentakelsen understreker følelsen av at noe er ugjenkallelig.","Gjentakelsen viser at dikteren mangler ordforråd."),
    ("repetition","Hvert avsnitt begynner med Vi husker for å binde teksten sammen.","Den gjentatte innledningen skaper sammenheng mellom avsnittene.","Alle avsnittene har identisk innhold."),
    ("rhythm","Hun stanset. Hun lyttet. Hun ventet.","Tre korte setninger gir handlingene tydelige rytmiske skiller.","En lang setning binder handlingene sammen uten punktum."),
    ("rhythm","Setningen veksler mellom korte og lange ledd for å variere rytmen.","Variasjonen i leddlengde påvirker tekstens rytme.","Alle leddene har samme lengde."),
    ("pace","Fortellingen oppsummerer tre år i én setning.","Fortellertiden er kort sammenlignet med tiden hendelsene dekker.","Fortellingen skildrer hvert øyeblikk gjennom tre år."),
    ("pace","Fortelleren bruker en hel side på å beskrive ett sekund.","Et kort øyeblikk får stor plass i fortellingen.","Fortelleren hopper over øyeblikket."),
    ("perspective","Jeg så henne gå, men visste ikke hva hun tenkte.","Jeg-fortelleren beskriver en observasjon uten tilgang til hennes tanker.","Fortelleren kjenner hennes tanker."),
    ("perspective","Fortelleren gjengir tankene til både Nora og Emil.","Fortelleren har tilgang til begge personenes tanker.","Fortelleren gjengir bare Noras tanker."),
    ("cohesion","Det regnet. Derfor ble kampen utsatt.","Overgangen uttrykker en årsakssammenheng.","Overgangen uttrykker en motsetning."),
    ("cohesion","Det regnet. Likevel fortsatte kampen.","Overgangen markerer at kampen fortsatte til tross for regnet.","Overgangen forklarer at kampen ble avlyst."),
    ("composition","Artikkelen åpner med en scene og forklarer bakgrunnen senere.","Scenen kommer før bakgrunnsinformasjonen.","Bakgrunnsinformasjonen kommer før scenen."),
    ("composition","Fortellingen begynner ved slutten av reisen og går deretter tilbake til avreisen.","Hendelsene presenteres utenfor kronologisk rekkefølge.","Hendelsene presenteres fra avreise til ankomst i kronologisk rekkefølge."),
)

def build():
    rows=[]
    for i,(category,original,equivalent,changed) in enumerate(CASES):
        options=[equivalent,changed] if i%2==0 else [changed,equivalent]
        rows.append(dict(id=f"meaning-v1:{i}",category=category,original=original,
                         options=options,correct=i%2,training_approved=False))
    return dict(format="aha-meaning-curriculum-v1",mode="synthetic",
                cases=rows,categories=dict(Counter(r["category"] for r in rows)),
                independent_evaluation=False,training_authorized=False)

def grade(responses):
    rows={r["id"]:r for r in build()["cases"]}
    if not isinstance(responses,dict) or not set(responses)<=set(rows):
        raise ValueError("Unknown exercise")
    if any(type(v) is not int or v not in (0,1) for v in responses.values()):
        raise ValueError("Invalid response")
    return dict(answered=len(responses),correct=sum(v==rows[k]["correct"] for k,v in responses.items()),
                total=len(rows),independent_evaluation=False)
