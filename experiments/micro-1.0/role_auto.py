"""Locate person and object spans in a small, unmarked Bokmål grammar.

This is a deterministic recognizer, not general named-entity recognition.
When both sentences cannot be parsed uniquely, do not answer.
"""
import argparse
import json
import re

from role_evidence import FORM, TIME, TWO, source_answer

NAMES = frozenset("""
ada aksel alva alvar anne arild arne ask astrid bente bjørn brit celine eirin
elli ellinor emil emrik even fridtjof hans hedda henrik håkon ida iben
ingrid ivar iver jan jo jonas jorunn jørgen kaja kari karl lars lea line lise marte
mats mikkel mina nora odd oda ola olav paula per petter randi rolf runa rune
sander signe silje siri sofie sondre stella sverre synne terje tiril tora
torgeir vera vetle vigdis ylva åsa åse åshild
""".split())
OBJECTS = frozenset("""
albumet ark arket arkivet avisen ballen bagen bildet bladet
blekket blomsten blyanten boka boken bollen bordet brettet brevet brikken
bøtten delen dokken dukken døra døren eske esken figuren flaska flasken
fjæra fjæren glasset gulroten hammeren handlenettet hatten heftet jakka
jakken kameraet kartet kassa kassen klokka kniven kompasset kopp koppen
kortet krukka krukken kruset kurven lampa lampen lappen linjalen lykta
lykten læreboka læreboken mappa mappen maska masken matpakken medaljen
modellen notatboka notatet nøkkelen ordlista papiret passeren penn pennen
penselen plakaten posen rapporten ringen rullen sekken skjerfet skissen
skjea skjeen skjellet skuffa skuffen skåla skålen steinen stolen tauet
tegningen termos termosen tråden tøyet tøykurven vasen veska vesken vinduet
""".split())
DETERMINERS = frozenset("en ei et den det min mitt din ditt sin sitt".split())
ADJECTIVES = frozenset("blå rød røde grønn grønne gul gule hvit hvite svart svarte "
                      "stor store liten lille gamle ny nye tom tomme full fulle".split())
FIRST = r"[A-ZÆØÅÉÄÖÜ]"
LOWER = r"[a-zæøåéèäöü]+"
NAME_PART = rf"{FIRST}{LOWER}(?:-{FIRST}{LOWER})?"
P = rf"(?P<p>{NAME_PART}(?: {NAME_PART}){{0,2}})"
O = rf"(?P<o>{LOWER}(?: {LOWER}){{0,2}}?)"
O_FRONT = rf"(?P<o>{FIRST}{LOWER}(?: {LOWER}){{0,2}}?)"
V = r"(?P<v>[a-zæøå]+)"
N = r"(?: ikke)?"
T = rf"(?i:{TIME})"
GRAMMAR = tuple(re.compile(pattern) for pattern in (
    rf"{P} {V}{N} {O}(?: {T})?",
    rf"{O_FRONT} {V} {P}{N}(?: {T})?",
    rf"{T} {V} {P}{N} {O}",
))


def plausible_name(text):
    given = text.casefold().split()[0]
    return all(part in NAMES for part in given.split("-"))


def plausible_object(text):
    parts = text.casefold().split()
    if not parts or parts[-1] not in OBJECTS:
        return False
    prefix = parts[:-1]
    if prefix and prefix[0] in DETERMINERS:
        prefix = prefix[1:]
    return all(word in ADJECTIVES for word in prefix)


def infer_spans(scene):
    if not isinstance(scene,str) or len(scene)>4096 or "[" in scene or "]" in scene:
        return None
    parts = TWO.fullmatch(scene)
    if not parts:
        return None
    output = []
    for i,clause in enumerate(parts.groups(),1):
        matches = set()
        for rule in GRAMMAR:
            m = rule.fullmatch(clause[:-1])
            if (m and m["v"] in FORM and plausible_name(m["p"]) and plausible_object(m["o"])):
                matches.add((m.span("p"),m.span("o")))
        if len(matches)!=1:
            return None
        pair, = matches
        for role,(start,end) in zip(("p","o"),pair,strict=True):
            base = parts.start(i)
            output.append({"start":base+start,"end":base+end,"role":role,
                           "text":clause[start:end]})
    return sorted(output,key=lambda s:s["start"])


def answer_unmarked(scene, question):
    spans = infer_spans(scene)
    prefix = {"span_mode":"automatic-narrow-v1"}
    if spans is None:
        return {**prefix,"status":"unsupported","reason":"could_not_locate_spans"}
    marked = scene
    for span in reversed(spans):
        a,b = span["start"],span["end"]
        marked=marked[:a]+f'[{span["role"]}:{span["text"]}]'+marked[b:]
    return {**prefix,**source_answer(marked,question)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",required=True)
    p.add_argument("--question",required=True)
    a = p.parse_args()
    print(json.dumps(answer_unmarked(a.scene,a.question),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
