"""Controlled syntax v2: vary word positions and prompt phrasing, preserve split groups."""
import argparse
import itertools
import json
from pathlib import Path
from norwegian_syntax import SUBJECTS, VERBS, STARTERS, ADVERBS, group_for, item

PERMUTATIONS=tuple(itertools.permutations(range(4)))


def order(words,i,j,n,variant):
    # Variant permutations differ, and position depends on the group and item.
    permutation=PERMUTATIONS[(7*i+5*j+3*n+11*variant)%len(PERMUTATIONS)]
    return ", ".join("«"+words[k]+"»" for k in permutation)


def records():
    for i,subject in enumerate(SUBJECTS):
        for j,(verb,obj) in enumerate(VERBS):
            bucket=(i+j)%8
            split="test" if bucket==0 else "validation" if bucket==1 else "train"
            key=f"{i}-{j}"
            group=group_for(key,split)
            for n,(skill,modifier) in enumerate(
                    [("hovedsetning",s) for s in STARTERS]+
                    [("leddsetning",a) for a in ADVERBS]):
                for variant in range(2):
                    words=(subject,verb,obj,modifier)
                    listed=order(words,i,j,n,variant)
                    if skill=="hovedsetning":
                        prompt=(f"Bruk alle ordene: {listed}. Begynn med «{modifier}». Skriv hele hovedsetningen."
                                if variant==0 else
                                f"Lag en hovedsetning med {listed}. Sett «{modifier}» først.")
                        answer=f"{modifier} {verb} {subject} {obj}."
                        explanation="Det finitte verbet følger tidsleddet i denne hovedsetningen."
                    else:
                        prompt=(f"Ordne {listed} etter «Jeg vet at». Svar bare med leddsetningen."
                                if variant==0 else
                                f"Fullfør «Jeg vet at ___» med {listed}. Skriv bare ordene i riktig rekkefølge.")
                        answer=f"{subject} {modifier} {verb} {obj}"
                        explanation="Setningsadverbet står foran det finitte verbet i denne leddsetningen."
                    row=item(key,n*2+variant,group,skill,prompt,answer,explanation)
                    row["id"]=f"grammar:syntax-v2:{key}:{n}:{variant}"
                    row["source"]["revision"]="syntax-v2"
                    yield row


def write(path):
    rows=list(records())
    with Path(path).open("x",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print("Syntax v2 exercises:",write(p.parse_args().out))
