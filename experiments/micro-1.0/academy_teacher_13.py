"""13.1. Synthetic Norwegian teacher. No user messages or stored exercise state."""
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"knowledge"))
import academy_evidence_reasoning as evidence

SIGNALS = ("ja", "nei", "tror ja", "tror nei", "mener ja", "mener nei")
LABELS = {"reported_support":"støtte", "reported_challenge":"motstand",
          "conflicting_observations":"konflikt", "insufficient_observations":"uavklart"}
REASONS = {
    "støtte": "Observasjonene støtter påstanden.",
    "motstand": "Observasjonene taler mot påstanden.",
    "konflikt": "Observasjonene spriker.",
    "uavklart": "Det mangler observasjoner.",
}
CHECKS = {
    "støtte":"Gjenta målingen med en annen kilde.",
    "motstand":"Gjenta målingen med en annen kilde.",
    "konflikt":"Sammenlign målinger med samme metode.",
    "uavklart":"Be om en observasjon.",
}
TASKS = ("Vurder", "Forklar", "Undersøk")


def teach(signals):
    target = evidence.claim("demo","prøven","varm")
    sources = []
    for letter,signal in signals:
        if signal not in SIGNALS:
            raise ValueError("Unsupported signal")
        verb = "er" if signal.endswith("ja") else "ikke er"
        if signal.startswith("mener"):
            # Personal opinions are not observations.
            continue
        prefix = "Hypotesen i demo er" if signal.startswith("tror") else "Observasjonen i demo viser"
        sources.append(evidence.source(letter.lower(),str(len(sources)),
                       f"{prefix} at prøven {verb} varm."))
    result = evidence.assess(target,sources)
    if result["unsupported_sources"] or result["out_of_scope_statements"]:
        raise ValueError("Unparsed teacher material")
    label = LABELS[result["status"]]
    return label,REASONS[label],CHECKS[label]


def reserved(values):
    """Hold back every fourth ordered pattern, stratified across signals."""
    return sum((i+1)*SIGNALS.index(v) for i,v in enumerate(values[::-1])) % 4 == 0


def cases(split):
    # Hold back both the subject and source order used by the browser.
    if split == "train":
        configs = [(s,letters) for s in ("Y","Z","Q","M")
                   for letters in ("A","B","C","AC","CA","BC","CB","ABC","CBA")]
    elif split == "validation":
        configs = [("X",letters) for letters in ("A","B","AB","BA","BAC")]
    elif split == "extension":
        configs = [("Y","ABCE"),("Z","ECBA")]
    elif split == "reserved":
        configs = [("X","BADC")]
    elif split == "stress":
        # D is a new identifier. BAC and BAD differ only in the third source ID.
        configs = [("X","BAD"),("X","BADC")]
    else:
        raise ValueError("Unknown split")
    for subject,letters in configs:
        for values in product(SIGNALS,repeat=len(letters)):
            if split in ("extension","reserved") and reserved(values) != (split=="reserved"):
                continue
            signals = list(zip(letters,values))
            prefix = subject+" varm?"+"".join(f" {k}: {v}." for k,v in signals)
            answers = teach(signals)
            for task,answer in zip(TASKS,answers):
                yield (task,prefix+" "+task+":",answer)


def tokenizer():
    from aha_tokenizer import learn
    # Keep subject/source letters separate and avoid merges across words.
    import re
    words = sorted({word for row in cases("train") for field in row[1:]
                    for word in re.findall(r"\w+",field)})
    return learn(words*2,512)


# 13.2: paired claims about public access at one stated time.
VENUES = ("butikken","kafeen","parken","hallen","kinoen","klubben")
FORMS = (
    ("{n} er åpen", "{n} er stengt", "{n} kan være åpen", "{n} kan være stengt"),
    ("{n} tar imot besøkende", "{n} tar ikke imot besøkende",
     "jeg tror {n} er åpen", "jeg tror {n} er stengt"),
    ("alle får komme inn i {n}", "ingen får komme inn i {n}",
     "kanskje er {n} åpen", "kanskje er {n} stengt"),
    ("{n} er ikke stengt", "{n} er ikke åpen",
     "det er mulig at {n} er åpen", "det er mulig at {n} er stengt"),
    ("publikum får komme inn i {n}", "publikum får ikke komme inn i {n}",
     "jeg tror {n} tar imot besøkende", "jeg tror ikke {n} tar imot besøkende"),
)
TASK_NAMES = ("Vurder","Forklar","Undersøk")
ADVICE = {"støtte":"Sjekk åpningstiden hos en annen kilde.",
          "motstand":"Sjekk åpningstiden hos en annen kilde.",
          "konflikt":"Sjekk om kildene gjelder samme inngang.",
          "uavklart":"Be om en direkte observasjon."}


def paragraphs(split):
    if split not in ("train","mix","new"):
        raise ValueError("Unknown split")
    labels = {}
    for a,b,invert in product(range(4),range(4),range(2)):
        votes = [("ja","nei","tror ja","tror nei")[x ^ invert] for x in (a,b)]
        labels[a,b,invert] = teach(list(zip("AB",votes)))[0]
    for n in VENUES:
        for left,right in product(range(len(FORMS)),repeat=2):
            group = "new" if 4 in (left,right) else "mix" if left==right else "train"
            if group!=split:
                continue
            for a,b in product(range(4),repeat=2):
                x,y = FORMS[left][a].format(n=n),FORMS[right][b].format(n=n)
                if x==y:
                    continue
                for invert,prop in enumerate(("åpen","stengt")):
                    label = labels[a,b,invert]
                    prefix = (f"Påstand: {n} er {prop} klokka tolv. "
                              f"Ada skriver om tidspunktet: «{x.capitalize()}.» Emil skriver: «{y.capitalize()}.» ")
                    for task,answer in zip(TASK_NAMES,(label,REASONS[label],ADVICE[label])):
                        yield task,prefix+task+":",answer


def paragraph_tokenizer(rows):
    from aha_tokenizer import learn
    import re
    words = sorted({word for row in rows for field in row[1:] for word in re.findall(r"\w+",field)})
    return learn(words*2,640)


def free_probes():
    for text,label in [
        ("Er kinoen åpen nå? Liv forteller at hun nettopp fikk kjøpe billett og gå inn.", "støtte"),
        ("Er hallen stengt? Alle som møter opp nå, blir avvist ved døra.", "støtte"),
        ("Er kafeen åpen? Eieren bekrefter at den holder stengt i hele dag.", "motstand"),
        ("Er parken stengt? Vakten slipper alle som vil inn akkurat nå.", "motstand"),
        ("Er butikken åpen? Eva sier ja, men Jon sier at den er stengt.", "konflikt"),
        ("Er klubben stengt? To vakter gir motsatt beskjed om det.", "konflikt"),
        ("Er kinoen åpen? Ingen har sjekket det ennå.", "uavklart"),
        ("Er hallen stengt? Per gjetter at den er åpen. Liv er usikker.", "uavklart"),
    ]:
        yield "Vurder", text+" Vurder:", label


def readings():
    """Synthetic clause supervision. Reserve FORMS[4] and all free probes."""
    extra = (
        ("besøkende får komme inn i {n}", "besøkende får ikke komme inn i {n}",
         "jeg tror besøkende får komme inn i {n}", "jeg tror ikke besøkende får komme inn i {n}"),
        ("publikum får adgang til {n}", "publikum får ikke adgang til {n}",
         "jeg tror publikum får adgang til {n}", "jeg tror ikke publikum får adgang til {n}"),
        ("{n} tar imot publikum", "{n} tar ikke imot publikum",
         "jeg tror {n} tar imot publikum", "jeg tror ikke {n} tar imot publikum"),
        ("{n} slipper inn folk", "{n} slipper ikke inn folk",
         "jeg tror {n} slipper inn folk", "jeg tror ikke {n} slipper inn folk"),
    )
    for n in VENUES:
        for forms in FORMS[:4]+extra:
            for clause,label in zip(forms,("åpen","stengt","usikkert","usikkert")):
                yield "Tolk",clause.format(n=n).capitalize()+". Tolk:",label


def parse_paragraph(prompt):
    import re
    pattern = (r"Påstand: (\w+) er (åpen|stengt) klokka tolv\. "
               r"Ada skriver om tidspunktet: «([^«»]+)\.» Emil skriver: «([^«»]+)\.» Vurder:")
    match = re.fullmatch(pattern,prompt)
    if not match:
        return None
    venue,claim,a,b = match.groups()
    if venue not in VENUES or any(re.findall(r"\b(?:"+"|".join(VENUES)+r")\b",clause.lower()) != [venue]
                                  for clause in (a,b)):
        return None
    return claim,a,b


def combine(claim,values):
    if claim not in ("åpen","stengt") or len(values)!=2:
        raise ValueError("Expected one claim and two readings")
    if any(v not in ("åpen","stengt","usikkert") for v in values):
        return None
    signals = [(origin, "tror ja" if value=="usikkert" else "ja" if value==claim else "nei")
               for origin,value in zip("AB",values)]
    label,reason,_=teach(signals)
    return label,reason,ADVICE[label]

def fresh_readings():
    # Unseen combinations of known fragments. No claim or source wrappers.
    for venue in VENUES:
        for line,label in (("Folk får adgang til ","åpen"),("Folk får ikke adgang til ","stengt"),
                           ("Jeg tror folk får adgang til ","usikkert"),
                           ("Jeg tror ikke folk får adgang til ","usikkert")):
            yield "Tolk",line+venue+". Tolk:",label
        for tail,label in ((" slipper inn publikum","åpen"),(" slipper ikke inn publikum","stengt"),
                           (" slipper inn besøkende","åpen"),(" slipper ikke inn besøkende","stengt")):
            yield "Tolk",venue.capitalize()+tail+". Tolk:",label
