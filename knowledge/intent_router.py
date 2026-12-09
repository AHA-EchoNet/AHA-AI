"""Bounded intent routing; suggestions never read or mutate memory."""
import re
import unicodedata

SELECTOR=re.compile(
    r"(?:hva husker du om|hva registrerte jeg om)\s+«([^«»\r\n]{1,120})»\s*[:–-]\s*«([^«»\r\n]{1,120})»"
    r"(?:\s+(opprinnelig|nå|gjeldende))?\s*[?]?",re.IGNORECASE)
MEMORY_PREFIX=re.compile(r"^(?:hva husker du\b|hva registrerte jeg\b|hva sa jeg\b|husker du\b|husk\b|glem\b|slett\b|korriger\b)",re.IGNORECASE)
DRAFT_PREFIX=re.compile(r"^(?:skriv et utkast\b|lag et utkast\b|generer tekst\b|fortsett teksten\b)",re.IGNORECASE)


def classify(question,draft=False):
    if not isinstance(question,str) or not question.strip() or len(question)>2000 or type(draft) is not bool:
        raise ValueError("Invalid routing input")
    q=unicodedata.normalize("NFC",question).strip()
    match=SELECTOR.fullmatch(q)
    if match:
        subject,field=match.group(1).strip(),match.group(2).strip()
        if subject and field and all(ord(c)>=32 and ord(c)!=127 for c in subject+field):
            return {"route":"memory_confirm","subject":subject,"field":field,
                    "when":"original" if (match.group(3) or "").casefold()=="opprinnelig" else "current"}
    if MEMORY_PREFIX.match(q):
        return {"route":"memory_clarify"}
    if DRAFT_PREFIX.match(q):
        return {"route":"draft_opt_in"}
    return {"route":"knowledge_with_draft" if draft else "knowledge"}


def guidance(intent):
    route=intent["route"]
    messages={
        "memory_confirm":"Bekreft at du vil hente denne opplysningen fra den lokale hukommelsen.",
        "memory_clarify":"Bruk hukommelsespanelet, eller skriv: Hva husker du om «emne»: «egenskap»? Ingen opplysninger er hentet eller endret.",
        "draft_opt_in":"Fri tekstgenerering finnes i Micro-demonstrasjonen. Her kan du velge eksperimentell modelltekst knyttet til et fagspørsmål. Ingen tekst er generert.",
    }
    if route not in messages:
        raise ValueError("No routing guidance required")
    return {"status":"routing_guidance","answer":None,"evidence":[],
            "message":messages[route],"intent":intent}
