"""Produce an unapproved review file from the pinned editorial revision."""
import json
import sys
from pathlib import Path
from catalog import Snapshot
from places import pieces, fields, windows, normalize
from train_places import digest, protect_holdout
from editorial import scan

HERE = Path(__file__).parent
TRAIN = {
    "tretten_kirke": (1, "Kom tårnet før hvitmalingen?", "Kom hvitmalingen før tårnet?"),
    "brokke_kraftverk_valle": (1, "Er 880 megawattimer energien levert på to timer?",
                               "Er 880 megawattimer energien levert på én time?"),
    "landvik_kirke_grimstad": (0, "Ble noe av steinen brukt ved andre hus?",
                               "Ble all steinen værende på kirketomta?"),
    "laudal_kraftverk_lindesnes": (2, "Kan vannet gi energi flere steder på veien mot havet?",
                                   "Er hele fallet brukt opp etter det første kraftverket?"),
    "finnskogbanen": (1, "Tok de to delene like lang tid i eksemplet?",
                     "Var gjennomsnittsfarten lik på begge underlagene i eksemplet?"),
    "homborsund_fyr_grimstad": (2, "Fortsatte folk å jobbe der etter automatiseringen?",
                                "Forsvant bemanningen før automatiseringen?"),
    "ringebu_prestegard": (1, "Omfattet fredningen begge stabburene?",
                        "Omfattet fredningen både fjøset og vognskjulet?"),
    "sondeled_kirke_risor": (1, "Kom utvidelsen før bordkledningen?",
                          "Kom bordkledningen før utvidelsen?")
}


def draft(root):
    source = Snapshot(root)
    if source.rev != json.loads((HERE/"overlap70.json").read_text())["history_go"]:
        raise ValueError("unexpected History-Go revision")
    source.read("data/places/manifest.json")
    rows = {r["id"]: r for r in scan(root)}
    held = json.loads((HERE/"held67.json").read_text())
    if set(held) & TRAIN.keys():
        raise ValueError("split collision")
    pairs = {k: dict(field="popupDesc", index=i, yes=y, no=n) for k,(i,y,n) in TRAIN.items()}
    pairs.update(held)
    approvals = {}
    seen = set()
    for key, pair in pairs.items():
        row = rows[key]
        doc = source.load(row["path"])
        passage = list(pieces(fields(doc)[pair["field"]]))[pair["index"]]
        signatures = {passage.casefold(), *windows(passage)}
        for label in ("yes", "no"):
            question = normalize(pair[label]).casefold()
            if not question.endswith("?") or question in signatures:
                raise ValueError(key)
            signatures.add(question)
        if seen & signatures:
            raise ValueError("overlap")
        seen.update(signatures)
        approvals[key] = dict(split="test" if key in held else "train", reviewer="",
            sha256=row["sha256"], pair_sha256=digest(json.dumps(pair,sort_keys=True).encode()),
            editorial=False, sources=False, rights=False, privacy=False, overlap=False)
    protect_holdout(approvals, pairs)
    return dict(revision=source.rev, pairs=pairs, approvals=approvals)


if __name__ == "__main__":
    print(json.dumps(draft(sys.argv[1]), ensure_ascii=False, indent=2))
