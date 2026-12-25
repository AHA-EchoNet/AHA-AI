"""Conservative source-only answers for two annotated Bokmål sentences.

Not an open-language parser, fact checker, or neural generation path.
Unsupported wording, zero supporting clauses, and conflicting candidates
never fall back to the extractive model's forced choice.
"""
import argparse
import json
import re
import unicodedata

FORMAT = "two-annotated-clauses-v1"
WORD = r"[^\W\d_]+"
SURFACE = r"[^\W\d_]+(?:[ '’-][^\W\d_]+)*"
PERSON = rf"\[p:(?P<person>{SURFACE})\]"
OBJECT = rf"\[o:(?P<object>{SURFACE})\]"
VERB = rf"(?P<verb>{WORD})"
NEG = r"(?P<neg> ikke)?"
TIME = r"(?:om morgenen|i går|senere|da|før pausen|i dag)"
TIMED = rf"(?P<time>{TIME})"
FORM = {
    "flyttet":"flyttet","flytta":"flyttet","fant":"fant","tok":"tok",
    "løftet":"løftet","løfta":"løftet","mistet":"mistet","mista":"mistet",
    "hentet":"hentet","henta":"hentet","bar":"bar","så":"så","la":"la",
    "vasket":"vasket","vaska":"vasket","åpnet":"åpnet","åpna":"åpnet",
    "lukket":"lukket","lukka":"lukket",
}
SHAPES = tuple(re.compile(p,re.IGNORECASE) for p in (
    rf"{PERSON} {VERB}{NEG} {OBJECT}(?: {TIMED})?",
    rf"{OBJECT} {VERB} {PERSON}{NEG}(?: {TIMED})?",
    rf"{TIMED} {VERB} {PERSON}{NEG} {OBJECT}",
))
QUESTIONS = {
    "person":re.compile(rf"hvem {VERB}{NEG}\?",re.IGNORECASE),
    "object":re.compile(rf"hva {VERB} noen{NEG}\?",re.IGNORECASE),
}
TWO = re.compile(r"\s*([^.!?\n]+\.)\s+([^.!?\n]+\.)\s*")
TAG = re.compile(rf"\[[po]:({SURFACE})\]")


def plain(clause):
    return TAG.sub(lambda m: m[1],clause)


def parse_clause(clause):
    # Do not rewrite text inside a span: answers must appear in the quote.
    core = clause[:-1]
    match = next((m for pat in SHAPES if (m := pat.fullmatch(core))),None)
    if not match or match["verb"].casefold() not in FORM:
        return None
    return {"predicate":FORM[match["verb"].casefold()],"negative":bool(match["neg"]),
            "time_qualifier":match["time"],
            "person":match["person"],"object":match["object"],"quote":plain(clause)}


def parse_question(question):
    if not isinstance(question,str) or len(question)>4096:
        return None
    normalized = " ".join(question.split())
    for kind,pattern in QUESTIONS.items():
        match = pattern.fullmatch(normalized)
        if match and (predicate := FORM.get(match["verb"].casefold())):
            return kind,predicate,bool(match["neg"])
    return None


def source_answer(scene, question):
    def result(status, **data):
        return {"mode":FORMAT,"status":status,**data}

    if not isinstance(scene,str) or not isinstance(question,str) or len(scene)+len(question)>4096:
        return result("unsupported")
    parsed = parse_question(question)
    parts = TWO.fullmatch(scene)
    if not parts or parsed is None:
        return result("unsupported")
    kind,predicate,expected_negation = parsed
    entries = [parse_clause(sentence) for sentence in parts.groups()]
    if any(entry is None for entry in entries):
        return result("unsupported")
    if any(entries[0][role].casefold() == entries[1][role].casefold() for role in QUESTIONS):
        return result("unsupported")

    matches = [e for e in entries if e["predicate"] == predicate
               and e["negative"] == expected_negation]
    if not matches:
        return result("not_in_source")
    # The supported questions have no time qualifier. A dated occurrence
    # supports an occurrence, but a dated non-occurrence does not establish
    # an unqualified negative. Do not discard the clause and guess another.
    if expected_negation and any(e["time_qualifier"] is not None for e in matches):
        return result("unsupported",reason="time_scope_required")
    if len(matches) != 1:
        return result("ambiguous",quotes=[e["quote"] for e in matches])
    entry, = matches
    return result("answered",answer=entry[kind],quote=entry["quote"])


# Explicit source-bound location questions. Unqualified current-location,
# home-address, and identity questions are intentionally not interpreted.
LOCATION_NAME_PART=r"[A-ZÆØÅÉÄÖÜ][a-zæøåéèäöü]+(?:-[A-ZÆØÅÉÄÖÜ][a-zæøåéèäöü]+)?"
LOCATION_NAME=rf"(?P<person>{LOCATION_NAME_PART}(?: {LOCATION_NAME_PART}){{0,2}})"
LOCATION_VALUE=r"(?P<location>[^\W\d_]+(?:[ -][^\W\d_]+){0,3})"
_LOCATION_QUESTIONS=tuple((kind,re.compile(pattern)) for kind,pattern in (
    ("where",rf"(?i:hvor er) {LOCATION_NAME} (?i:ifølge (?:kilden|teksten|loggen|notatet))\??"),
    ("where",rf"(?i:hvor står det at) {LOCATION_NAME} (?i:(?:befinner|oppholder) seg)\??"),
    ("listed",rf"(?i:hvor er) {LOCATION_NAME} (?i:oppført i (?:oversikten|notatet|loggen|lista))\??"),
    ("room",rf"(?i:hvilket rom (?:har|er)) {LOCATION_NAME}(?i:(?: fått plass i| i| knyttet til| oppført for)?) (?i:ifølge (?:loggen|kilden|notatet|teksten))\??"),
    ("room",rf"(?i:hvilket rom er (?:oppgitt|knyttet|oppført) (?:for|til)) {LOCATION_NAME} (?i:i (?:notatet|oversikten|romlista|loggen))\??"),
    ("label",rf"(?i:hvilket sted er oppgitt for) {LOCATION_NAME} (?i:ifølge (?:loggen|kilden|notatet|teksten))\??"),
    ("workplace",rf"(?i:hvilket arbeidslokale står oppført for) {LOCATION_NAME} (?i:ifølge (?:loggen|kilden|notatet|teksten))\??"),
))
# Complete, declarative clauses only. Distinguish a physical-presence
# statement from a record/room/work assignment, and retain the relation.
_LOCATION_CLAUSES=tuple((kind,re.compile(pattern)) for kind,pattern in (
    ("presence",rf"{LOCATION_NAME} (?:er|holder til|oppholder seg|befinner seg|sitter) (?P<prep>i|på|ved) {LOCATION_VALUE}"),
    ("presence",rf"Notatet opplyser at {LOCATION_NAME} (?:er|befinner seg|oppholder seg) (?P<prep>i|på|ved) {LOCATION_VALUE}"),
    ("presence",rf"(?P<prep>Ved|I|På) {LOCATION_VALUE} finner man {LOCATION_NAME}"),
    ("room",rf"Rommet til {LOCATION_NAME} er {LOCATION_VALUE}"),
    ("room",rf"På romoversikten er {LOCATION_VALUE} ført opp for {LOCATION_NAME}"),
    ("room",rf"I dagens romoversikt er {LOCATION_VALUE} stedet der {LOCATION_NAME} er"),
    ("room",rf"Når det gjelder {LOCATION_NAME}, er rommet {LOCATION_VALUE}"),
    ("room",rf"I romlista finner vi {LOCATION_NAME} (?P<prep>i|ved|på) {LOCATION_VALUE}"),
    ("listed",rf"Dagens liste plasserer {LOCATION_NAME} (?P<prep>i|på|ved) {LOCATION_VALUE}"),
    ("assignment",rf"{LOCATION_NAME} har fått plass (?P<prep>i|på) {LOCATION_VALUE}"),
    ("workplace",rf"Arbeidsstedet til {LOCATION_NAME} er {LOCATION_VALUE}"),
    ("workplace",rf"I dag har {LOCATION_NAME} sin arbeidsplass (?P<prep>i|på) {LOCATION_VALUE}"),
))
_LOCATION_BLOCKED=frozenset("ikke aldri ingen et en ei kanskje muligens angivelig trolig visstnok dersom hvis ellers og eller men uten etter før tidligere snart senere nå klokken klokka i på ved reise vei nærheten".split())
_LOCATION_HEADER=re.compile(r"Fiktiv romlogg fra "+LOCATION_NAME_PART+r"\.")
_LOCATION_SENTENCES=re.compile(r"\s*[^.!?\n]+\.(?:\s+[^.!?\n]+\.){0,2}\s*")


def location_question(question):
    if not isinstance(question,str) or len(question)>2000:return None
    q=" ".join(unicodedata.normalize("NFC",question).split())
    for kind,pattern in _LOCATION_QUESTIONS:
        match=pattern.fullmatch(q)
        if match:
            return kind,match["person"]
    return None


def location_mentions(text,person):
    if not isinstance(text,str) or not isinstance(person,str):return False
    return re.search(r"(?<![\w-])"+re.escape(person)+r"(?![\w-])",text,re.IGNORECASE) is not None


def _location_clause(sentence):
    core=sentence[:-1]
    matches=[]
    for kind,regex in _LOCATION_CLAUSES:
        m=regex.fullmatch(core)
        if not m:continue
        loc=m["location"]
        if set(re.findall(r"[^\W\d_]+",loc.casefold()))&_LOCATION_BLOCKED:continue
        matches.append({"kind":kind,"person":m["person"],"location":loc,
                        "preposition":m.groupdict().get("prep"),"quote":sentence})
    return matches[0] if len(matches)==1 else None


def location_answer(scene,question):
    """Read one explicit source-bound binding, never infer present whereabouts.

    Restrict this route to one or two unambiguous declarative clauses. Any
    unexplained extra clause, conflicting or repeated binding, or incomplete
    proper name prevents an answer. Quoted source is the actual supporting
    sentence; capitalization in the displayed answer changes no meaning.
    """
    parsed=location_question(question)
    if parsed is None:return {"status":"unsupported","reason":"source_scope_required"}
    kind,person=parsed
    if not isinstance(scene,str) or len(scene)>4096 or not location_mentions(scene,person):
        return {"status":"not_in_source"}
    if not _LOCATION_SENTENCES.fullmatch(scene):
        return {"status":"unsupported","reason":"unrecognized_location_source"}
    parts=re.findall(r"[^.!?\n]+\.",scene)
    parts=[part.strip() for part in parts]
    room_log=bool(parts and _LOCATION_HEADER.fullmatch(parts[0]))
    if room_log:parts=parts[1:]
    if not 1<=len(parts)<=2:
        return {"status":"unsupported","reason":"location_scope_requires_review"}
    entries=[_location_clause(s) for s in parts]
    if any(e is None for e in entries):
        return {"status":"unsupported","reason":"location_source_requires_review"}
    # A partial mention of a longer person's name is not the same identity.
    key=person.casefold()
    if any(e["person"].casefold()!=key and location_mentions(e["person"],person) for e in entries):
        return {"status":"unsupported","reason":"person_identity_requires_review"}
    exact=[e for e in entries if e["person"].casefold()==key]
    if not exact:return {"status":"not_in_source"}
    if len(exact)!=1:return {"status":"ambiguous","quotes":[e["quote"] for e in exact]}
    e=exact[0]
    if kind=="room" and not (room_log or e["kind"]=="room"):
        return {"status":"unsupported","reason":"room_label_not_established"}
    if kind=="workplace" and e["kind"]!="workplace":
        return {"status":"unsupported","reason":"workplace_not_established"}
    if kind=="where" and e["kind"] not in ("presence","room"):
        return {"status":"unsupported","reason":"assignment_is_not_observed_presence"}
    relation=e["preposition"]
    # The literal preposition is part of a where answer. "Ved" never becomes
    # "i"; the room label alone is used only for explicit room assignments.
    value=e["location"]
    if relation and (kind in ("where","listed") or relation.casefold()=="ved"):
        value=relation+" "+value
    return {"status":"answered","answer":value[0].upper()+value[1:]+".","quote":e["quote"]}


# Bounded source-scoped yes/no/unknown. A lack of evidence is never a negative
# fact. This extends the existing reader and selection/audit contract, not
# the controlled observation parser or a second knowledge engine.
_POLAR_SUBJECT=rf"(?P<subject>{LOCATION_NAME_PART}(?: {LOCATION_NAME_PART}){{0,2}}|[a-zæøåéèäöü]+)"
_POLAR_VALUE=r"(?P<value>[^\W\d_]+(?:[ -][^\W\d_]+){0,3}?)"
_POLAR_SCOPE=r"(?i:ifølge (?:kilden|teksten|loggen|notatet|oversikten|listen|lista))"
_POLAR_PRED=r"(?P<predicate>er|har)"
_POLAR_Q=tuple(re.compile(p) for p in (
    rf"(?P<predicate>[Ee]r|[Hh]ar) {_POLAR_SUBJECT} {_POLAR_VALUE} {_POLAR_SCOPE}\??",
    rf"{_POLAR_SCOPE}, (?P<predicate>[Ee]r|[Hh]ar) {_POLAR_SUBJECT} {_POLAR_VALUE}\??",
    rf"(?P<predicate>[Hh]ar) {_POLAR_SUBJECT} (?i:med seg) {_POLAR_VALUE} {_POLAR_SCOPE}\??",
    rf"(?P<predicate>[Hh]ar) {_POLAR_SUBJECT} {_POLAR_VALUE} (?i:med seg) {_POLAR_SCOPE}\??",
))
_POLAR_BLOCKED=set("ikke aldri ingen intet ingenting bare både enten eller og men hvis dersom kanskje muligens angivelig trolig visstnok sannsynligvis mulig kan kunne skal skulle vil ville må måtte bør burde egentlig nå akkurat snart tidligere senere før etter i på ved under over med seg der her alltid ofte sjelden delvis så vidt".split())
_POLAR_PRONOUN=set("jeg du han hun hen den det de vi dere noen alle hvem hva denne dette dette den".split())
_POLAR_STMT=tuple((kind,re.compile(p)) for kind,p in (
    ("fact",rf"(?:Notatet (?:sier|opplyser|bekrefter) at |Loggen (?:sier|opplyser|bekrefter) at )?{_POLAR_SUBJECT} {_POLAR_PRED}(?P<negative> ikke)? {_POLAR_VALUE}"),
    ("fact",rf"{_POLAR_SUBJECT} (?P<predicate>har)(?P<negative> ikke)? med seg {_POLAR_VALUE}"),
    ("fact",rf"{_POLAR_SUBJECT} (?P<predicate>har)(?P<negative> ikke)? {_POLAR_VALUE} med seg"),
    ("unknown",rf"Det er (?:uavklart|ukjent|ikke avklart|ikke oppgitt) om {_POLAR_SUBJECT} {_POLAR_PRED} {_POLAR_VALUE}"),
    ("unknown",rf"Om {_POLAR_SUBJECT} {_POLAR_PRED} {_POLAR_VALUE}, er (?:uavklart|ukjent|ikke avklart|ikke oppgitt)"),
    ("unknown",rf"(?:Notatet|Loggen|Listen|Oversikten) (?:avklarer|avgjør) ikke om {_POLAR_SUBJECT} {_POLAR_PRED} {_POLAR_VALUE}"),
))
# Only a narrow recognizable synthetic heading can be skipped. A source
# sentence with potentially relevant content must never be ignored.
_POLAR_HEADER=re.compile(r"(?:Fiktiv|Tenkt|Oppdiktet) (?:logg|notat|liste|oversikt|pakkeliste|romlogg) fra "+LOCATION_NAME_PART+r"\.")


def _polar_terms(subject,predicate,value):
    subj=subject.casefold()
    words=value.casefold().split()
    if subj in _POLAR_PRONOUN or not words or set(re.split(r"[ -]+",value.casefold()))&_POLAR_BLOCKED:
        return None
    # A marked scope is not a request for real-time or unsourced whereabouts.
    if predicate.casefold()=="er" and words[0] in {"en","ei","et","den","det"}:
        return None
    if predicate.casefold()=="har":
        # Keep possession questions separate from arbitrary perfect-tense
        # action or subordinate clauses. Bare nouns may be asked as one word.
        if (words[0] in {"en","ei","et","den","det"} and len(words)<2) or (words[0] not in {"en","ei","et","den","det"} and len(words)>1):
            return None
    return subj,predicate.casefold(),value.casefold()


def polarity_question(question):
    if not isinstance(question,str) or len(question)>2000:
        return None
    q=" ".join(unicodedata.normalize("NFC",question).split())
    matches=[]
    for regex in _POLAR_Q:
        m=regex.fullmatch(q)
        if m:
            parsed=_polar_terms(m["subject"],m["predicate"],m["value"])
            if parsed is not None:matches.append(parsed)
    # Alternative word order may overlap, but never accept competing parses.
    unique=list(dict.fromkeys(matches))
    return unique[0] if len(unique)==1 else None


def polarity_mentions(text, query):
    if not isinstance(text,str) or query is None:
        return False
    return location_mentions(text,query[0])


def _polarity_clause(sentence):
    entries=[]
    for kind,regex in _POLAR_STMT:
        m=regex.fullmatch(sentence[:-1])
        if m:
            key=_polar_terms(m["subject"],m["predicate"],m["value"])
            if key is not None:
                label="Uavklart." if kind=="unknown" else "Nei." if m.groupdict().get("negative") else "Ja."
                entries.append((key,label))
    entries=list(dict.fromkeys(entries))
    return entries[0] if len(entries)==1 else None


def polarity_answer(scene,question):
    query=polarity_question(question)
    if query is None:
        return {"status":"unsupported","reason":"explicit_source_scope_required"}
    if not isinstance(scene,str) or len(scene)>4096 or not polarity_mentions(scene,query):
        return {"status":"not_in_source"}
    if not _LOCATION_SENTENCES.fullmatch(scene):
        return {"status":"unsupported","reason":"source_polarity_requires_complete_clauses"}
    parts=[x.strip() for x in re.findall(r"[^.!?\n]+\.",scene)]
    if parts and _POLAR_HEADER.fullmatch(parts[0]):parts=parts[1:]
    if not 1<=len(parts)<=2:
        return {"status":"unsupported","reason":"source_polarity_scope_requires_review"}
    entries=[_polarity_clause(s) for s in parts]
    if any(e is None for e in entries):
        return {"status":"unsupported","reason":"source_polarity_requires_review"}
    # Partial name matching does not bind an identity.
    if any(e[0][0]!=query[0] and location_mentions(e[0][0],query[0]) for e in entries):
        return {"status":"unsupported","reason":"person_identity_requires_review"}
    matches=[(e[1],s) for e,s in zip(entries,parts) if e[0]==query]
    if not matches:
        return {"status":"not_in_source"}
    if len(matches)!=1:
        return {"status":"ambiguous","quotes":[q for _,q in matches]}
    answer,quote=matches[0]
    return {"status":"answered","answer":answer,"quote":quote}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",required=True)
    p.add_argument("--question",required=True)
    a = p.parse_args()
    print(json.dumps(source_answer(a.scene,a.question),ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
