"""Original synthetic source-reading benchmark with entirely held-out domains."""
import argparse
import json
from pathlib import Path
from norwegian_syntax import group_for

DOMAINS={
    "train":(("film","filmstudioet"),("sprak","språkverkstedet"),
             ("samfunn","samfunnslaboratoriet"),("mat","matverkstedet")),
    "validation":(("historie","historiearkivet"),("pedagogikk","skolen")),
    "test":(("naturvitenskap","laboratoriet"),("psykologi","refleksjonsverkstedet")),
}
NAMES=(("Ada","Emil","Nora"),("Ivar","Sara","Ola"),("Mina","Jon","Ada"),
       ("Emil","Nora","Ivar"),("Sara","Ola","Mina"),("Jon","Ada","Emil"))
LABELS=("rød","blå")
SEP=" Spørsmål til teksten: "


def records():
    for split,domains in DOMAINS.items():
        for domain,setting in domains:
            for j,(first,second,absent) in enumerate(NAMES):
                key=f"domain-reading-{domain}-{j}"
                group=group_for(key,split)
                for variant,(a,b) in enumerate((LABELS,LABELS[::-1])):
                    # Same question, swapped answer labels. Third person is absent.
                    source=(f"Fiktiv øvelse i {setting}. {first} fikk koden «{a}». "
                            f"{second} fikk koden «{b}».")
                    for k,(name,answer) in enumerate(((first,a),(second,b),(absent,"ukjent"))):
                        question=(source+SEP+f"Hvilken kode fikk {name}? "
                                  "Svar med én kode, eller «ukjent» hvis teksten ikke oppgir det.")
                        yield {"id":f"grammar:domain-reading:{domain}:{j}:{variant}:{k}",
                               "kind":"quiz","language":"nb","title":"Kildelesing: "+domain,
                               "group_id":group,"canonical_fact_ids":["synthetic-"+key],
                               "approved":True,"public_content":True,
                               "source":{"url":"https://example.invalid/aha-domain-reading/"+key,
                                         "revision":"domain-reading-v1","rights":"Original synthetic fixture",
                                         "reviewer":"synthetic-generator"},
                               "content":{"question":question,"answer":answer,
                                          "explanation":"Opplysningen må finnes i den aktuelle øvelsesteksten."}}


def write(path):
    rows=list(records())
    with Path(path).open("x",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print("Domain reading exercises:",write(p.parse_args().out))
