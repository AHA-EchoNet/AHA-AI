"""Original synthetic Norwegian practice corpus; never a production dataset."""
import argparse
import json
from pathlib import Path

from knowledge import split_for

NAMES = ("Ada", "Emil", "Nora", "Ivar", "Mina", "Lea", "Jonas", "Oda")
# Each family has its own language patterns and is assigned to only one split.
# All places, actions and situations are illustrative, not factual source material.
FAMILIES = [
    ("bibliotek", "train", ("boken","ordboken","romanen","diktboken","atlaset","heftet","avisen","novellen"),
     ("På biblioteket åpnet {n} {o} og leste noen sider.",
      "Selv om det var sent, ville {n} lese videre i {o}.",
      "«Jeg trenger litt ro», sa {n}, og la {o} på bordet.")),
    ("verksted", "train", ("hammeren","sagen","filen","tangen","penselen","linjalen","skrutrekkeren","børsten"),
     ("Før arbeidet begynte, fant {n} frem {o}.",
      "{n} undersøkte {o} nøye for å se om utstyret var i orden.",
      "Da oppgaven var ferdig, ryddet {n} bort {o}.")),
    ("kjokken", "train", ("gulroten","poteten","agurken","paprikaen","tomaten","løken","pæren","appelsinen"),
     ("{n} vasket {o} under kaldt vann før måltidet.",
      "På kjøkkenbenken lå {o}, som {n} hadde gjort klar.",
      "For å unngå søl skar {n} opp {o} på en fjøl.")),
    ("hage", "train", ("spaden","raken","vannkannen","hagesaksen","krukken","bøtten","kurven","kosten"),
     ("Etter regnet hentet {n} {o} fra skuret.",
      "Det var fremdeles vått ute, men {n} bar {o} inn i hagen.",
      "Da vinden økte, satte {n} {o} i ly ved veggen.")),
    ("musikk", "train", ("gitaren","fiolinen","fløyten","klarinetten","trompeten","mandolinen","trekkspillet","celloen"),
     ("Før konserten stemte {n} {o} eller gjorde instrumentet klart.",
      "Mens de andre lyttet, prøvde {n} {o} i det stille rommet.",
      "Etter øvingen pakket {n} {o} forsiktig ned.")),
    ("reise", "train", ("kofferten","sekken","vesken","posen","bagen","kartet","billetten","jakken"),
     ("Da toget kom, tok {n} med seg {o} inn i vognen.",
      "Ved vinduet fant {n} en ledig plass og la fra seg {o}.",
      "Før avstigning sjekket {n} at {o} var med.")),
    ("kontor", "train", ("rapporten","søknaden","avtalen","oversikten","notatet","planen","listen","meldingen"),
     ("{n} leste gjennom {o} før møtet begynte.",
      "Etter en kort samtale rettet {n} en uklar formulering i {o}.",
      "Dersom kollegaene var enige, kunne {n} sende {o} videre.")),
    ("atelier", "train", ("tegningen","skissen","plakaten","illustrasjonen","akvarellen","kollasjen","modellen","fotografiet"),
     ("I atelieret studerte {n} {o} fra flere vinkler.",
      "Lyset falt skrått over {o}, og {n} flyttet lampen nærmere.",
      "«Nå ser jeg forskjellen», sa {n}, mens {o} lå fremme.")),
    ("strand", "validation", ("skjellet","steinen","fjæren","tauet","flasken","pinnen","glasset","nettet"),
     ("Langs stranden fikk {n} øye på {o} i sanden.",
      "Bølgene slo mot land da {n} plukket opp {o}.",
      "Uten å skynde seg gikk {n} videre med {o} i hånden.")),
    ("teater", "validation", ("manuset","masken","hatten","frakken","skjerfet","brevet","stolen","lykten"),
     ("Like før forestillingen la {n} {o} på scenen.",
      "Bak sceneteppet så {n} at {o} fortsatt var synlig.",
      "Da lyset ble slukket, flyttet {n} {o} tilbake på plass.")),
    ("museum", "test", ("vasen","koppen","skålen","krukken","figuren","ringen","brosjen","medaljen"),
     ("I utstillingssalen betraktet {n} {o} bak glasset.",
      "Med et langsomt skritt nærmet {n} seg monteren med {o}.",
      "På vei ut fortalte {n} en venn om {o} i utstillingen.")),
    ("skole", "test", ("blyanten","pennen","viskelæret","passeren","notatboken","læreboken","krittet","arket"),
     ("Ved timens start tok {n} frem {o} fra sekken.",
      "Læreren ventet mens {n} gjorde {o} klar til bruk.",
      "Da klokken ringte, la {n} {o} tilbake i sekken.")),
]


def group_for(family, split):
    # Fixed v1 selection independent of model results. Entire template families
    # are held out; no random split of near-identical template variants.
    for index in range(10000):
        group = f"norwegian-practice-v1:{family}:{index}"
        if split_for(group) == split:
            return group
    raise RuntimeError("Could not assign family")


def records():
    for family, split, objects, templates in FAMILIES:
        group = group_for(family, split)
        for index, (name, obj) in enumerate(zip(NAMES, objects)):
            scenario = f"{family}:{index}"
            sentences = [t.format(n=name,o=obj) for t in templates]
            base = {"language":"nb","title":f"Språkøvelse: {family}",
                    "group_id":group,"approved":True,"public_content":True,
                    "canonical_fact_ids":[f"synthetic:{scenario}"],
                    "source":{"url":f"https://example.invalid/aha-practice/{scenario}",
                              "revision":"synthetic-practice-v1",
                              "rights":"Original synthetic fixture; demo only",
                              "reviewer":"synthetic-generator"}}
            for j, text in enumerate(sentences):
                yield {**base,"id":f"practice:{scenario}:text:{j}","kind":"writing",
                       "content":{"text":text}}
            for key, question, answer in [
                    ("object", f"Hvilken gjenstand eller ting omtales i setningen «{sentences[0]}»?", obj),
                    ("person", f"Hvem er personen i setningen «{sentences[0]}»?", name)]:
                yield {**base,"id":f"practice:{scenario}:quiz:{key}","kind":"quiz",
                       "content":{"question":question,"answer":answer,
                                  "explanation":f"Svaret er {answer}, som er nevnt i setningen."}}


def write(out):
    rows = list(records())
    with Path(out).open("x",encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")
    return len(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    print(f"Synthetic records: {write(p.parse_args().out)}")
