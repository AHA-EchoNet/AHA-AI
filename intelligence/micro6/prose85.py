"""Synthetic prose augmentation and separate paired evaluation."""

# Each row consists of context, cause, effect, assertion, denial and uncertainty.
TRAINING = [
    ("En buss ble stående i tunnelen.","motorfeilen","forsinkelsen",
     "Verkstedet bekrefter at motorfeilen førte til forsinkelsen.",
     "Sjåføren presiserte at motorfeilen ikke førte til forsinkelsen.",
     "Motorfeilen kan ha forsinket bussen, men det er ennå uavklart."),
    ("Et lager måtte tømmes.","vannskaden","flyttingen",
     "Varene ble flyttet fordi vannet hadde trengt inn.",
     "Flyttingen var planlagt lenge før vannskaden og skyldtes ikke den.",
     "Vannskaden og flyttingen er nevnt i samme brev uten nærmere forklaring."),
    ("Et tre falt over veien.","stormen","trefallet",
     "Treet veltet som følge av stormen, ifølge kommunen.",
     "Skogbrukssjefen utelukker stormen som forklaring på trefallet.",
     "Treet ble funnet etter stormen. Årsaken er ikke kjent."),
    ("Fabrikken sendte folk hjem.","råvaremangelen","permitteringen",
     "Ledelsen oppga råvaremangelen som årsak til permitteringen.",
     "Det var sviktende salg, ikke mangel på råvarer, som førte til permitteringen.",
     "Flere ansatte lurer på om råvaremangelen var årsaken."),
    ("Skolen utsatte turen.","varselet","utsettelsen",
     "Rektor forklarte at det var varselet som utløste utsettelsen.",
     "Rektor avviste at varselet hadde noe med utsettelsen å gjøre.",
     "Varselet kom like før utsettelsen. Skolen har ikke oppgitt noen grunn."),
    ("Museet fikk flere gjester.","kampanjen","økningen",
     "Evalueringen tilskriver kampanjen hele økningen.",
     "Økningen hadde ingen sammenheng med kampanjen.",
     "Kampanjen er en mulig forklaring, men tallene gir ikke noe klart svar."),
    ("Hallen ble evakuert.","røykutviklingen","evakueringen",
     "Brannvesenet slo fast at røykutviklingen utløste evakueringen.",
     "Det var ikke røykutviklingen som utløste evakueringen.",
     "Det er uklart om røykutviklingen førte til evakueringen."),
    ("Elva gikk over breddene.","snøsmeltingen","flommen",
     "Målingene viser at flommen skyldtes snøsmeltingen.",
     "Snøsmeltingen spilte ingen rolle for flommen, ifølge målingene.",
     "Snøen smeltet samme uke. Ingen har fastslått hvorfor elva steg.")
]

FRESH = [
    ("Avisen kom ut en dag for sent.","papirmangelen","forsinkelsen",
     "Trykkeriet manglet papir og måtte derfor vente med å trykke avisen.",
     "Papiret var på plass i tide. Redaktøren avkrefter at papirmangelen forsinket utgivelsen.",
     "Trykkeriet hadde lite papir. Om det forsinket avisen, vet vi ikke."),
    ("Et kor mistet flere medlemmer.","kontingenten","utmeldingene",
     "Alle som sluttet, oppga at de gjorde det på grunn av kontingenten.",
     "Styret undersøkte saken og konkluderte med at kontingenten ikke var grunnen til utmeldingene.",
     "Utmeldingene kom da kontingenten ble satt opp, men ingen ble spurt om hvorfor de sluttet."),
    ("En bro ble sperret for trafikk.","rustangrepet","sperringen",
     "Ingeniøren forklarer at rustangrepet gjorde sperringen nødvendig.",
     "Sperringen skyldtes et sykkelritt. Rustangrepet var uten betydning for avgjørelsen.",
     "Rust ble oppdaget under inspeksjonen. Kommunen ville ikke si om det var derfor broen ble sperret."),
    ("En forestilling ble avlyst.","sykdommen","avlysningen",
     "Hovedrolleinnehaveren ble syk og det var grunnen til at forestillingen ble avlyst.",
     "Teatersjefen understreker at avlysningen ikke skyldtes sykdommen.",
     "Sykdom ble nevnt som en mulighet. Teateret har foreløpig ikke gitt noen forklaring."),
    ("En fjellsti fikk ny trasé.","erosjonen","omleggingen",
     "Erosjonen var så omfattende at kommunen måtte legge om stien.",
     "Kommunen tilbakeviser at erosjonen førte til omleggingen.",
     "Erosjonen er omtalt i sakslisten. Der står det ingenting om årsaken til omleggingen."),
    ("Et bakeri kasserte dagens deig.","temperaturfallet","kasseringen",
     "Bakeren oppgir temperaturfallet som den eneste grunnen til kasseringen.",
     "Bakeren sier at temperaturfallet ikke påvirket beslutningen om å kassere deigen.",
     "Temperaturen falt i løpet av natten. Det gjenstår å undersøke om det fikk følger for deigen.")
]


def rows(groups):
    for context,x,y,*facts in groups:
        for label,fact in enumerate(facts):
            for flip in range(2):
                neg = " ikke" if flip else ""
                yield f"Lederen sier at rapporten viser at {x}{neg} forårsaket {y}.",context+" "+fact,2 if label==2 else label^flip
