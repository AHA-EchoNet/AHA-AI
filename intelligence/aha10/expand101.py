"""10.1 extension. Run as a fresh process so 10.0 stays reproducible."""
import sys
from pathlib import Path
import numpy as np
import dialogue as d
from transformer import Decoder

CITY = ["hvilken by er {} hjemme i ?", "kan du si hvor {} bor ?", "hvor er {} bosatt ?",
        "hvor holder {} til ?", "hvor bor {} nå ?", "i hvilken by bor {} ?"]
JOB = ["hva jobber {} med ?", "hva er {} sitt yrke ?", "hvilken jobb har {} ?",
       "hva gjør {} på jobb ?", "hva er yrket til {} ?"]
NEW = ["sara sofie per emil henrik julie maria olav tor nina leif erik",
       "ålesund larvik fredrikstad sandnes skien moss narvik tønsberg lillehammer haugesund kongsberg gjøvik",
       "ingeniør sykepleier snekker arkitekt designer journalist pianist tannlege elektriker frisør biolog kokebokforfatter"]
original = d.turns


def scenario(rng,held=False):
    if rng.random()<.55:
        return original(rng,held)
    s,q,a = d.make(rng,held)
    person = next(w for w in d.tokens(q) if w in d.NAMES)
    city = "bor" in q or "bosted" in q
    q = rng.choice(CITY if city else JOB).format(person)
    if rng.random()<.35:
        other = next(w for w in d.tokens(s) if w in d.NAMES and w!=person)
        q += " og "+other+" ?"
        words = d.tokens(s)
        i = words.index(other)
        pair = [next(w for w in words[i:] if w in bank) for bank in (d.CITIES,d.JOBS)]
        a = d.response(other,pair,city)
    return s,q,a


def enable():
    if d.turns is scenario:
        return
    for group,words in zip([d.NAMES,d.CITIES,d.JOBS],NEW):
        group.extend(words.split())
    for w in (" ".join(NEW)+" bosatt holder nå jobb gjør").split():
        if w not in d.IDS:
            d.IDS[w] = len(d.VOCAB)
            d.VOCAB.append(w)
    d.turns = scenario


def init(path):
    model = Decoder(len(d.VOCAB))
    with np.load(path,allow_pickle=False) as z:
        n = len(z["vocab_order"])
        if z["vocab_order"].tolist()!=d.VOCAB[:n]:
            raise ValueError("vocabulary")
        for k,w in model.p.items():
            if k=="word":
                w[:n] = z[k]
            elif k=="out":
                w[:,:n] = z[k]
            else:
                w[:] = z[k]
    return model


if __name__=="__main__":
    enable()
    from train10 import train
    train(Path(sys.argv[2]),1500,sys.argv[1],True,True,init)
