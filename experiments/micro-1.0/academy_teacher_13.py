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
