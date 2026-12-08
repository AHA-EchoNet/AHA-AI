"""Synthetic Bokmal word-order composition benchmark with held-out word combinations."""
import argparse
import json
from pathlib import Path
from knowledge import split_for

SUBJECTS=("Ada","Emil","Nora","Ivar","Sara","Ola","Mina","Jon")
VERBS=(("leser","avisen"),("skriver","brevet"),("vasker","koppen"),
       ("åpner","døren"),("kjøper","maten"),("tegner","kartet"))
STARTERS=("I dag","Etter lunsj","Om kvelden")
ADVERBS=("ikke","alltid","ofte")


def group_for(key,split):
    for i in range(10000):
        group=f"syntax-v1:{key}:{i}"
        if split_for(group)==split:
            return group
    raise RuntimeError("Cannot allocate group")


def records():
    for i,subject in enumerate(SUBJECTS):
        for j,(verb,obj) in enumerate(VERBS):
            # All lexical items occur in training; exact subject/verb pairs do not
            # cross splits. This measures recombination, not unseen vocabulary.
            bucket=(i+j)%8
            split="test" if bucket==0 else "validation" if bucket==1 else "train"
            key=f"{i}-{j}"
            group=group_for(key,split)
            for n,starter in enumerate(STARTERS):
                question=f"Begynn med «{starter}»: «{subject} {verb} {obj}.» Skriv hele setningen."
                answer=f"{starter} {verb} {subject} {obj}."
                explanation="I denne hovedsetningen står det finitte verbet på andre leddplass."
                yield item(key,n,group,"hovedsetning",question,answer,explanation)
            for n,adverb in enumerate(ADVERBS):
                question=f"Sett ordene «{subject}», «{verb}», «{obj}» og «{adverb}» i riktig rekkefølge etter «Jeg vet at». Svar bare med leddsetningen."
                answer=f"{subject} {adverb} {verb} {obj}"
                explanation="I denne leddsetningen står setningsadverbet før det finitte verbet."
                yield item(key,3+n,group,"leddsetning",question,answer,explanation)


def item(key,n,group,skill,question,answer,explanation):
    return {"id":f"grammar:syntax:{key}:{n}","kind":"quiz","language":"nb",
            "title":"Norsk grammatikk: "+skill,"group_id":group,
            "canonical_fact_ids":["synthetic-syntax:"+key],
            "approved":True,"public_content":True,
            "source":{"url":"https://example.invalid/aha-syntax/"+key,
                      "revision":"syntax-v1","rights":"Original synthetic fixture",
                      "reviewer":"synthetic-generator"},
            "content":{"question":question,"answer":answer,"explanation":explanation}}


def write(path):
    rows=list(records())
    with Path(path).open("x",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print("Syntax exercises:",write(p.parse_args().out))
