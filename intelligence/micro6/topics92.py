"""Fictional matched passages. Shared lead mentions both events."""
CASES = [
    ("Rapporten tar opp saltet og korrosjonen.","saltet","korrosjonen",
     "Metallet tæret fordi det var utsatt for salt.",
     "Prøvene avkrefter at saltet forårsaket korrosjonen.",
     "Saltinnholdet er oppgitt i tabellen. Korrosjonen er beskrevet i bildetekstene."),
    ("Protokollen omtaler bruddet og trykkfallet.","bruddet","trykkfallet",
     "Da røret sprakk, slapp luft ut og trykket sank som følge av lekkasjen.",
     "Trykket hadde allerede falt. Bruddet kan ikke ha vært årsaken.",
     "Begge hendelsene ble meldt inn på samme vakt."),
    ("Årsberetningen nevner jernbanen og byveksten.","jernbanen","byveksten",
     "Forfatteren konkluderer med at byen vokste på grunn av jernbanen.",
     "Forfatteren avviser jernbanen som forklaring på byveksten.",
     "Et kapittel handler om togtrafikk. Et annet viser befolkningstall."),
    ("Forsøksloggen beskriver oppvarmingen og utvidelsen.","oppvarmingen","utvidelsen",
     "Staven ble lengre fordi temperaturen steg.",
     "Staven ble strukket mekanisk. Oppvarmingen hadde ingen virkning på lengden.",
     "Først står temperaturene oppført. Deretter følger lengdemålene."),
    ("I notatet omtales gjødslingen og algeveksten.","gjødslingen","algeveksten",
     "Tilførselen av gjødsel fikk algene til å vokse raskere.",
     "Gjødslingen ble utelukket som årsak til algeveksten.",
     "Gjødslingen fant sted i april. Algene ble observert i juni."),
    ("Verksmesteren omtaler vibrasjonene og slitasjen.","vibrasjonene","slitasjen",
     "Han fastslår at vibrasjonene førte til slitasjen på lageret.",
     "Han presiserer at slitasjen førte til vibrasjonene, ikke omvendt.",
     "Han ber om en undersøkelse av om det finnes en sammenheng."),
    ("Referatet nevner omleggingen og innsparingen.","omleggingen","innsparingen",
     "Regnskapet viser at den nye arbeidsmåten gjorde driften billigere.",
     "Rabatter ga hele innsparingen. Omleggingen bidro ikke.",
     "Deltakerne diskuterte begge sakene før lunsj."),
    ("I avisen står det om raset og flodbølgen.","raset","flodbølgen",
     "Steinmassene traff vannet og satte dermed bølgen i bevegelse.",
     "Flodbølgen kom fra et jordskjelv. Raset ble avvist som årsak.",
     "Fotografen tok bilder av begge hendelsene fra samme utsiktspunkt.")
]


def extra(topic):
    _,x,y,*_ = topic
    return (f"Utvalget undersøkte {x} og {y}.",x,y,
            f"Undersøkelsen viste at {x} var årsaken til {y}.",
            f"Utvalget avviste at {x} var årsaken til {y}.",
            f"Vedlegget nevner {x}. En annen del av rapporten omtaler {y}.")
