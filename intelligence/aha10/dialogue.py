"""Synthetic, explicitly fictional profiles. No imported personal records."""
import random
import re
import numpy as np

NAMES = "ada aksel anne arne astrid bente bjørn dag elin eva finn gro hans ida ingeborg jon kari knut lars liv mats nora ola pia".split()
CITIES = "oslo bergen tromsø alta drammen trondheim bodø stavanger hamar arendal molde kristiansand".split()
JOBS = "lege baker lærer fotograf maler tømrer pilot sjåfør kokk gartner musiker forfatter".split()
SPECIAL = ["<pad>","<start>","<kilde>","<spørsmål>","<svar>","<slutt>"]
VOCAB = SPECIAL+NAMES+CITIES+JOBS+[
    ".", "?", "bor","i","og","er","som","jobber","hvor","hva","med","har",
    "sitt","yrke","hvilket","til","står","ikke","det","teksten","arbeider","byen","by",
    "hjemme","hos","bosted","yrket","tilhører","sin","hjem","hva slags","en",
    "hvilken","gå","tilbake","kilden","oppgitt","på","sted","kan","du","si","meg",
    "om","fortell","hei","jeg","heter","aha","velkommen","takk","bare","hyggelig",
    "hvem","ingen","informasjon","finnes","opplysninger","mangler","om","personen"]
VOCAB = list(dict.fromkeys(w for w in VOCAB if " " not in w))
IDS = {w:i for i,w in enumerate(VOCAB)}
UNKNOWN = "det står ikke i teksten ."
QUESTIONS = [
    ["hvor bor {} ?","hvilken by bor {} i ?","hva er bosted til {} ?"],
    ["hva jobber {} som ?","hvilket yrke har {} ?","hva arbeider {} som ?"]]


def tokens(text):
    return re.findall(r"\w+|[^\w\s]",text.casefold())


def prompt(source,question,focus=False):
    facts = tokens(source)
    if focus:
        targets = [w for w in tokens(question) if w in NAMES][-1:]
        facts = [w for item in facts for w in (["<kilde>",item] if item in targets else [item])]
    parts = ["<start>","<kilde>"]+facts+["<spørsmål>"]+tokens(question)+["<svar>"]
    return [IDS[w] for w in parts]


def choices(i,values,held):
    return [v for j,v in enumerate(values) if ((i+j)%5==0)==held]


def make(rng,held=False,novel=False):
    names = rng.sample(NAMES,3)
    profiles = []
    facts = []
    for name in names[:2]:
        i = NAMES.index(name)
        city,job = (rng.choice(choices(i,vs,held)) for vs in (CITIES,JOBS))
        profiles.append((city,job))
        facts.append(rng.choice([f"{name} bor i {city} og er {job} .",
                                 f"{name} er {job} og bor i {city} .",
                                 f"{name} bor i {city} . {name} jobber som {job} ."]))
    which = rng.randrange(2) if rng.random()<.8 else 2
    kind = rng.randrange(2)
    name = names[which]
    question = rng.choice(QUESTIONS[kind]).format(name)
    if novel:
        question = ("i hvilken by bor {} ?" if not kind else "hva er {} ?").format(name)
    source = " ".join(facts)
    answer = UNKNOWN if which==2 else name+(" bor i " if not kind else " er ")+profiles[which][kind]+" ."
    return source,question,answer


def batch(rng,size,focus=False,multi=False):
    pairs = []
    for _ in range(size):
        s,q,a = turns(rng) if multi else make(rng)
        prefix = prompt(s,q,focus)
        answer = [IDS[w] for w in tokens(a)]+[IDS["<slutt>"]]
        pairs.append((prefix+answer[:-1],[-1]*(len(prefix)-1)+answer))
    length = max(len(x) for x,_ in pairs)
    X = np.zeros((size,length),int)
    Y = np.full_like(X,-1)
    for i,(x,y) in enumerate(pairs):
        X[i,:len(x)],Y[i,:len(y)] = x,y
    return X,Y


def turns(rng,held=False):
    s,q,a = make(rng,held)
    name = next(w for w in tokens(q) if w in NAMES)
    other = next(w for w in tokens(s) if w in NAMES and w!=name)
    facts = tokens(s)
    def profile(n):
        start = facts.index(n)
        end = next((i for i in range(start+1,len(facts))
                    if facts[i] in NAMES and facts[i]!=n),len(facts))
        group = facts[start:end]
        return next(w for w in group if w in CITIES),next(w for w in group if w in JOBS)
    city = "bor" in q or "bosted" in q
    mode = rng.randrange(5)
    if mode==0:
        return s,q,a
    if mode==1:
        return s,q+" og "+other+" ?",response(other,profile(other),city)
    if mode==2:
        suffix = " og yrket ?" if city else " og bosted ?"
        return s,q+suffix,UNKNOWN if name not in facts else response(name,profile(name),not city)
    if mode==3:
        return s,f"hva er yrket til {name} ?",UNKNOWN if name not in facts else response(name,profile(name),False)
    return s,f"fortell om {name} ?",UNKNOWN if name not in facts else response(name,profile(name),True,True)


def response(name,pair,city,both=False):
    place,job = pair
    return name+(f" bor i {place}" if city else f" er {job}")+(f" og er {job}" if both else "")+" ."
