"""Fresh synthetic evidence reading: varied wording, missing entities and attributes."""
import argparse
import json
from pathlib import Path
from norwegian_syntax import group_for

DOMAINS={
    "train":(("film","lydverkstedet"),("sprak","ordverkstedet"),("samfunn","bylaboratoriet"),("mat","prøvekjøkkenet")),
    "validation":(("historie","museumsmagasinet"),("pedagogikk","øvingsskolen")),
    "test":(("naturvitenskap","feltstasjonen"),("psykologi","samtalelaboratoriet")),
}
NAMES=(("Astrid","Birk","Celine"),("Birk","Dag","Eline"),("Celine","Eline","Frode"),
       ("Dag","Frode","Astrid"),("Eline","Astrid","Birk"),("Frode","Celine","Dag"))
TEMPLATES={
    "train":("direct","reversed","list","contrast"),
    "validation":("direct","list"),
    "test":("register","object-first"),
}
SEP=" Spørsmål: "
LABELS=("rav","jade")


def source(template,setting,first,second,field,a,b):
    intro=f"Fiktiv notis fra {setting}. "
    patterns={
        "direct":f"{first} har {field} «{a}». {second} har {field} «{b}».",
        "reversed":f"{second} fikk {field} «{b}», mens {first} fikk {field} «{a}».",
        "list":f"Registrert {field}: {first} = «{a}»; {second} = «{b}».",
        "contrast":f"For {first} er {field} «{a}», men for {second} er den «{b}».",
        "register":f"I registeret står {first} oppført med {field} «{a}» og {second} med {field} «{b}».",
        "object-first":f"«{b}» er {field} til {second}. «{a}» er {field} til {first}.",
    }
    return intro+patterns[template]


def question(template,name,field):
    if template in ("reversed","list","register"):
        return f"Oppgi {name} sin {field}."
    return f"Hvilken {field} har {name}?"


def records():
    for split,domains in DOMAINS.items():
        for domain,setting in domains:
            for j,(first,second,absent) in enumerate(NAMES):
                key=f"evidence-v2-{domain}-{j}"
                group=group_for(key,split)
                for t,template in enumerate(TEMPLATES[split]):
                    # Both attribute names occur in all splits and as absent
                    # attributes; the query field alone is not a gold label.
                    field,other=("kode","merke") if (j+t)%2==0 else ("merke","kode")
                    for variant,(a,b) in enumerate((LABELS,LABELS[::-1])):
                        src=source(template,setting,first,second,field,a,b)
                        cases=((first,field,a),(second,field,b),(absent,field,"ukjent"),
                               (first,other,"ukjent"))
                        for k,(name,asked,answer) in enumerate(cases):
                            q=question(template,name,asked)+" Svar med rav, jade eller ukjent."
                            yield {"id":f"grammar:evidence-v2:{domain}:{j}:{template}:{variant}:{k}",
                                   "kind":"quiz","language":"nb","title":"Kildeprøve v2: "+domain,
                                   "group_id":group,"canonical_fact_ids":["synthetic-"+key],
                                   "approved":True,"public_content":True,
                                   "source":{"url":"https://example.invalid/aha-evidence-v2/"+key,
                                             "revision":"evidence-v2","rights":"Original synthetic fixture",
                                             "reviewer":"synthetic-generator"},
                                   "content":{"question":src+SEP+q,"answer":answer,
                                              "explanation":"Svar bare ut fra den fiktive notisen."}}


def write(path):
    rows=list(records())
    with Path(path).open("x",encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print("Evidence v2 exercises:",write(p.parse_args().out))
