"""Bounded access-status reading in the demo. Statements are reports, not facts."""
import re
from academy_teacher_13 import VENUES, teach

PLACE = "(?:"+"|".join(VENUES)+")"
QUESTION = re.compile(rf"Er ({PLACE}) (åpen|stengt)(?: nå)?\?\s+",re.I)
REPORT = r"([A-ZÆØÅ][a-zæøå-]{1,29}) (sier|skriver|forteller|bekrefter|tror|gjetter|antar|mener) "
SPEECH = re.compile(REPORT+r"(?:at )?(.+)")
DELIMITER = re.compile(
    rf"[.!;]\s+|,?\s+men\s+|,?\s+og\s+(?=(?:at )?(?:{PLACE} (?:er|holder) |nå er )|(?-i:{REPORT}))",re.I)
UNCERTAIN = {"tror","gjetter","antar","mener"}
LABEL = {"åpen":"tyder på åpent","stengt":"tyder på stengt","usikker":"usikker opplysning",
         "sprik":"meldt uenighet","annen":"annet sted","tid":"annet tidspunkt","ukjent":"uklar formulering"}


def interpret(clause,venue,claim):
    speaker=None
    m=SPEECH.fullmatch(clause)
    if m:
        speaker,verb,clause=m.groups()
        if speaker in {"Ingen","Ikke","Kanskje"}:
            return None,"ukjent"
        if verb in UNCERTAIN:
            return speaker,"usikker"
    text=clause.casefold()
    if re.search(r"\b(i går|i morgen|tidligere|i fjor|neste uke)\b",text):
        return speaker,"tid"
    now = re.fullmatch(rf"(?:nå|i dag|akkurat nå) er ({PLACE}|den) ((?:ikke )?(?:åpen|stengt))",text)
    if now:
        text=f"{now[1]} er {now[2]}"
    places=set(re.findall(rf"\b{PLACE}\b",text))
    if places and venue not in places:
        if text.startswith(("den ", "han ", "hun ")):
            return speaker,"ukjent"
        return speaker,"annen"
    if speaker and text in ("ja","nei"):
        return speaker,claim if text=="ja" else ("stengt" if claim=="åpen" else "åpen")
    if re.fullmatch(r"(?:to (?:vakter|ansatte|kilder) gir motsatt beskjed|kildene er uenige)(?: om det)?",text):
        return speaker,"sprik"
    if re.fullmatch(r"(?:ingen (?:har sjekket det(?: ennå)?|vet om den er (?:åpen|stengt))|\w+ er usikker|kanskje .+)",text):
        return speaker,"usikker"
    thing=rf"(?:{venue}|den)"
    at=r"(?: nå| akkurat nå| i hele dag| i dag)?"
    direct=re.fullmatch(thing+r" (er ikke|ikke er|er|holder) (åpen|stengt)"+at,text)
    if direct:
        negative,state=direct.groups()
        if "ikke" in negative:
            state="stengt" if state=="åpen" else "åpen"
        return speaker,state
    if re.fullmatch(r"(?:han|hun|jeg) (?:nettopp )?fikk (?:kjøpe billett og )?gå inn",text):
        return speaker,"åpen"
    if re.fullmatch(r"(?:vakten|eieren) slipper (?:alle som vil|publikum|alle) inn"+at,text):
        return speaker or clause.split()[0],"åpen"
    if re.fullmatch(r"(?:vakten avviser alle ved inngangen|alle som møter opp(?: nå)?, blir avvist ved døra)",text):
        return speaker or ("Vakten" if text.startswith("vakten") else None),"stengt"
    access=re.fullmatch(r"(?:publikum|alle|besøkende) (får|får ikke|ikke får) komme inn(?: i "+venue+r")?"+at,text)
    if access:
        return speaker,"åpen" if access[1]=="får" else "stengt"
    return speaker,"ukjent"


def assess_text(text):
    from academy_causality_135 import WHY, assess_why
    why = WHY.match(text)
    if why and len(text) <= 1600:
        return assess_why(text, why)
    result=dict(status="uavklart",parts=[],verified=False)
    m=QUESTION.match(text)
    if not m or len(text)>1600:
        return result,"Start med et spørsmål som «Er hallen åpen?» og legg til et kort avsnitt."
    venue,claim=(s.casefold() for s in m.groups())
    result.update(venue=venue,claim=claim)
    other_places=set(re.findall(rf"\b{PLACE}\b",text.casefold()))-{venue}
    ambiguous_access=False
    pos=m.end()
    inherited=None
    for sep in list(DELIMITER.finditer(text,pos))+[None]:
        end=sep.start() if sep else len(text)
        raw=text[pos:end]
        quote=raw.strip().removesuffix(".").removesuffix("!")
        if not quote or len(quote)>250 or len(result["parts"])>=12:
            result["parts"]=[]
            return result,"Bruk mellom ett og tolv korte utsagn."
        start=pos+len(raw)-len(raw.lstrip())
        speech=SPEECH.fullmatch(quote)
        if speech:
            inherited=speech.groups()[:2]
        effective=quote
        if inherited and not speech:
            effective=" ".join((*inherited,quote))
        speaker,kind=interpret(effective,venue,claim)
        # A guard, an admission or a bare yes/no may concern another venue.
        if other_places and kind in {"åpen","stengt","sprik"} and not re.search(
                rf"\b{venue}\b",quote,re.I):
            ambiguous_access=True
            kind="ukjent"
        result["parts"].append(dict(start=start,end=start+len(quote),quote=quote,
                                    speaker=speaker,kind=kind,label=LABEL[kind]))
        if sep:
            if sep.group()[0] in ".!;":
                inherited=None
            pos=sep.end()
    kinds={p["kind"] for p in result["parts"]}
    states=sorted(kinds & {"åpen","stengt"})
    if other_places and any(re.search(r"\bden\b",p["quote"],re.I)
                                 for p in result["parts"]):
        return result,"Teksten nevner flere steder. Hvilket sted viser «den» til?"
    if ambiguous_access:
        return result,"Teksten nevner flere steder. Hvilket sted gjelder opplysningen om adgang?"
    if "sprik" in kinds or len(states)==2:
        result["status"]="konflikt"
        return result,"Teksten beskriver uenighet. Sjekk om opplysningene gjelder samme tidspunkt og inngang."
    if "ukjent" in kinds:
        return result,"Jeg kan ikke tolke alle utsagnene sikkert. Presiser hvem som fikk adgang og når."
    if not states:
        return result,"Teksten gir ingen tydelig opplysning om adgang til "+venue+" nå."
    # One direction of reported evidence. Never count repeated sources as independent.
    status,_,_=teach([("A","ja" if states[0]==claim else "nei")])
    result["status"]=status
    verb="støtter" if status=="støtte" else "taler mot"
    return result,f"Teksten {verb} påstanden om at {venue} er {claim}. Åpningstiden er ikke bekreftet."
