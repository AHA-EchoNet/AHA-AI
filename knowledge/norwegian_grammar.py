"""Original controlled Bokmal grammar exercises; synthetic demo only."""
import argparse
import json
from pathlib import Path

from knowledge import split_for

# Lexical items and their inflection are explicit, not guessed by suffix.
# Each lexeme bundle stays in one split, including all related prompts.
NOUNS = {
    "train": [("bil","bilen","biler","bilene"),("stol","stolen","stoler","stolene"),
              ("hund","hunden","hunder","hundene"),("katt","katten","katter","kattene"),
              ("bok","boken","boker","bokene"),("hus","huset","hus","husene"),
              ("bord","bordet","bord","bordene"),("kart","kartet","kart","kartene")],
    "validation": [("båt","båten","båter","båtene"),("kopp","koppen","kopper","koppene"),
                   ("brev","brevet","brev","brevene"),("skap","skapet","skap","skapene")],
    "test": [("sekk","sekken","sekker","sekkene"),("ring","ringen","ringer","ringene"),
             ("glass","glasset","glass","glassene"),("tak","taket","tak","takene")],
}
# Correct the irregular plural rather than teaching a fabricated form.
NOUNS["train"][4] = ("bok","boken","bøker","bøkene")

VERBS = {
    "train": [("lese","leser","leste"),("skrive","skriver","skrev"),
              ("kjøpe","kjøper","kjøpte"),("spille","spiller","spilte"),
              ("vaske","vasker","vasket"),("åpne","åpner","åpnet"),
              ("løpe","løper","løp"),("finne","finner","fant")],
    "validation": [("synge","synger","sang"),("tegne","tegner","tegnet"),
                   ("bære","bærer","bar"),("selge","selger","solgte")],
    "test": [("drikke","drikker","drakk"),("reise","reiser","reiste"),
             ("bygge","bygger","bygde"),("sove","sover","sov")],
}
NAMES = ("Ada","Emil","Nora","Ivar")
ADJECTIVES = (("fin","fint","fine"),("rød","rødt","røde"),
              ("stor","stort","store"),("gul","gult","gule"))


def group_for(key, split):
    for i in range(10000):
        group=f"grammar-v1:{key}:{i}"
        if split_for(group)==split:
            return group
    raise RuntimeError("Cannot assign group")


def records():
    def item(split, key, index, skill, question, answer, explanation):
        return {"id":f"grammar:{key}:{index}", "kind":"quiz", "language":"nb",
                "title":f"Norsk grammatikk: {skill}", "group_id":group_for(key,split),
                "canonical_fact_ids":[f"synthetic-grammar:{key}"],
                "approved":True,"public_content":True,
                "source":{"url":f"https://example.invalid/aha-grammar/{key}",
                          "revision":"grammar-v1","rights":"Original synthetic fixture",
                          "reviewer":"synthetic-generator"},
                "content":{"question":question,"answer":answer,"explanation":explanation}}
    for split, nouns in NOUNS.items():
        for singular, definite, plural, definite_plural in nouns:
            key=f"noun-{singular}"
            forms=(("bestemt form entall",singular,definite),
                   ("ubestemt form flertall",singular,plural),
                   ("bestemt form flertall",plural,definite_plural))
            for i,(target,base,answer) in enumerate(forms):
                yield item(split,key,i,"substantiv",f"Skriv «{base}» i {target}. Svar med ett ord.",
                           answer,f"{target.capitalize()} av substantivet er «{answer}».")
            for j,(common,neuter,many) in enumerate(ADJECTIVES):
                # The listed definite singular fixes common vs neuter gender.
                form=neuter if definite.endswith("et") else common
                article="et" if definite.endswith("et") else "en"
                yield item(split,key,3+j*2,"adjektivsamsvar",
                           f"Sett adjektivet «{common}» i riktig form: {article} ___ {singular}.",
                           form,"Adjektivet bøyes etter substantivets kjønn.")
                yield item(split,key,4+j*2,"adjektivsamsvar",
                           f"Sett adjektivet «{common}» i flertall: flere ___ {plural}.",
                           many,"Adjektivet står i flertallsform.")
    for split, verbs in VERBS.items():
        for infinitive,present,past in verbs:
            key=f"verb-{infinitive}"
            yield item(split,key,0,"verbbøying",f"Skriv «{infinitive}» i presens.",
                       present,"Presens brukes her om nåtid.")
            yield item(split,key,1,"verbbøying",f"Skriv «{infinitive}» i preteritum.",
                       past,"Preteritum brukes her om fortid.")
            for j,name in enumerate(NAMES):
                yield item(split,key,2+j*2,"ordstilling",
                           f"Begynn med «I går» og skriv om: «{name} {past} i stuen.»",
                           f"I går {past} {name} i stuen.",
                           "Et innledende tidsledd etterfølges av det finitte verbet i en hovedsetning.")
                yield item(split,key,3+j*2,"ordstilling",
                           f"Fullfør leddsetningen med ordene «{name}», «{present}» og «ikke»: Jeg vet at ___.",
                           f"{name} ikke {present}",
                           "I denne leddsetningen står setningsadverbet foran det finitte verbet.")


def write(path):
    rows=list(records())
    with Path(path).open("x",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    print(f"Grammar exercises: {write(p.parse_args().out)}")
