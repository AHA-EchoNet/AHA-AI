"""Train on fictional opening records. Real dates are supplied only at inference."""
import sys
from pathlib import Path
import expand101 as old
from expand101 import d,init

SITES = "operahuset grieghallen nationaltheatret biblioteket skolen fabrikken museet kinoen rådhuset stasjonen teateret galleriet".split()
YEARS = "1814 1854 1876 1880 1899 1905 1914 1920 1930 1945 1952 1963 1978 1982 1994 2000 2008 2010 2015 2021 2023 2025".split()
QUESTIONS = [["hvor ligger {} ?","hvilken by ligger {} i ?","hvor er {} ?"],
             ["når åpnet {} ?","hvilket år åpnet {} ?","når ble {} åpnet ?"],
             ["fortell om {} ?"]]
base_prompt = d.prompt


def prompt(source,question,focus=False):
    target = [w for w in d.tokens(question) if w in SITES]
    if not target or not focus:
        return base_prompt(source,question,focus)
    facts = [v for w in d.tokens(source) for v in (["<kilde>",w] if w==target[-1] else [w])]
    return [d.IDS[w] for w in ["<start>","<kilde>"]+facts+["<spørsmål>"]+d.tokens(question)+["<svar>"]]


def example(rng,held=False):
    names = rng.sample(SITES,3)
    facts = []
    records = []
    for name in names[:2]:
        i = SITES.index(name)
        city,year = (rng.choice(d.choices(i,vs,held)) for vs in (d.CITIES,YEARS))
        records.append((city,year))
        facts.append(rng.choice([f"{name} ligger i {city} og åpnet i {year} .",
                                 f"{name} åpnet i {year} og ligger i {city} ."]))
    index = rng.choice([0,1,0,1,0,1,2])
    mode = rng.randrange(3)
    q = rng.choice(QUESTIONS[mode]).format(names[index])
    if rng.random()<.25:
        index = 1 if index==0 else 0
        q += f" og {names[index]} ?"
    ans = d.UNKNOWN
    if index!=2:
        city,year = records[index]
        ans = names[index]+" "+[f"ligger i {city}",f"åpnet i {year}",
                                 f"ligger i {city} og åpnet i {year}"][mode]+" ."
    return " ".join(facts),q,ans


def mixed(rng,held=False):
    return old.scenario(rng,held) if rng.random()<.35 else example(rng,held)


def enable():
    if d.turns is mixed:
        return
    old.enable()
    for w in SITES+YEARS+"ligger åpnet når år ble".split():
        if w not in d.IDS:
            d.IDS[w] = len(d.VOCAB)
            d.VOCAB.append(w)
    d.prompt = prompt
    d.turns = mixed


if __name__=="__main__":
    enable()
    from train10 import train
    train(Path(sys.argv[2]),1600,sys.argv[1],True,True,init)
