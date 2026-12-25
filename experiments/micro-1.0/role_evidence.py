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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",required=True)
    p.add_argument("--question",required=True)
    a = p.parse_args()
    print(json.dumps(source_answer(a.scene,a.question),ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
