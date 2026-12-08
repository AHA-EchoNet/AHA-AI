"""Conservative source-only answers for two annotated Bokmål sentences.

Not an open-language parser, fact checker, or neural generation path.
Unsupported wording, zero supporting clauses, and conflicting candidates
never fall back to the extractive model's forced choice.
"""
import argparse
import json
import re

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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",required=True)
    p.add_argument("--question",required=True)
    a = p.parse_args()
    print(json.dumps(source_answer(a.scene,a.question),ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
