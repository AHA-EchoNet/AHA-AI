"""Opt-in, tab-local Norwegian exercise. Replay only validated fictional statements."""
import re
from dataclasses import dataclass

NAME = r"[A-ZÆØÅ][a-zæøå-]{1,29}"
NOUN = r"[a-zæøå][a-zæøå-]{0,29}"
CLAIM = re.compile(
    rf"(Rettelse: )?({NAME})(?: \((han|hun)\))? "
    rf"(?:(har) (en|ei|et) ({NOUN})|(gjør) ({NOUN})|(mener) at ([a-zæøå -]{{2,60}}?))"
    rf"( i stedet)?\.")
QUESTION = re.compile(rf"Hva (har|hadde|gjør|gjorde|mener|mente) ({NAME}|han|hun)( opprinnelig)?\?")
OWNER = re.compile(r"Hvem har (den|det)\?")
LIMIT = 16
HELP = "Prøv «Ada har en penn. Emil har et hus.» og «Hva har Emil?». Skriv «Avslutt øvelse» for å gå tilbake."


@dataclass(frozen=True)
class Entry:
    number: int
    person: str
    field: str
    value: str
    article: str
    pronoun: str
    previous: int | None
    source: str


def replay(lines):
    if not isinstance(lines,list) or len(lines)>LIMIT:
        raise ValueError("Invalid exercise history")
    history, pronouns = {}, {}
    for number,line in enumerate(lines,1):
        if not isinstance(line,str) or len(line)>160:
            raise ValueError("Invalid exercise line")
        match = CLAIM.fullmatch(line)
        if not match:
            raise ValueError("Unsupported statement")
        change,name,pronoun,has,article,item,does,activity,thinks,opinion,instead = match.groups()
        field = has or does or thinks
        value = item or activity or opinion
        if value in {"ingen","ikke","ingenting","annen","ny","stor","liten"} or (instead and not change) or name in {"Han","Hun","Den","Det","Jeg","Du","Vi","De","Ingen"}:
            raise ValueError("Ambiguous statement")
        if pronoun and pronouns.get(name,pronoun)!=pronoun:
            raise ValueError("Conflicting pronouns")
        if pronoun:
            pronouns[name] = pronoun
        chain = history.setdefault((name,field),[])
        if bool(change) != bool(chain):
            raise ValueError("Explicit correction required for an existing field")
        chain.append(Entry(number,name,field,value,article or "",pronoun or "",
                           chain[-1].number if chain else None,line))
    return history,pronouns


def ask(lines,text):
    """Return updated statements, display text and optional grounded answer."""
    history,pronouns = replay(lines)
    original = lines
    text = text.strip()
    if len(text)>600:
        return lines,HELP,None
    while "." in text:
        before,_,text = text.partition(".")
        lines = lines+[before.strip()+"."]
        text = text.strip()
    try:
        history,pronouns = replay(lines)
    except ValueError:
        return original,"Ingen endring. Bruk «Rettelse:» for et registrert felt. Øvelsen har plass til 16 utsagn.",None
    if not text:
        return lines,"Registrert i øvelsen. "+HELP,None
    owner = OWNER.fullmatch(text)
    question = QUESTION.fullmatch(text)
    if owner:
        candidates = [events[-1] for (_,field),events in history.items()
                      if field=="har" and (events[-1].article=="et")== (owner[1]=="det")]
        if len(candidates)!=1:
            return lines,"Hvilken gjenstand mener du?",None
        entry = candidates[0]
        answer = entry.person
    elif question:
        verb,name,earlier = question.groups()
        if name in ("han","hun"):
            names = [n for n,p in pronouns.items() if p==name]
            if len(names)!=1:
                return lines,"Hvem mener du? Bruk navnet.",None
            name = names[0]
        past = {"hadde":"har","gjorde":"gjør","mente":"mener"}
        chain = history.get((name,past.get(verb,verb)))
        if not chain:
            return lines,"Det er ikke oppgitt i denne øvelsen.",None
        entry = chain[0] if earlier or verb in past else chain[-1]
        answer = entry.value
    else:
        return original,HELP,None
    return lines,f"{answer} (utsagn {entry.number} i øvelsen)",entry
