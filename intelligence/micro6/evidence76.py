"""Opt-in evidence routing for short, curated Norwegian clauses."""
from collections import defaultdict, deque
import re

FORMS = {
    "førte til": "førte ikke til", "utløste": "utløste ikke",
    "forårsaket": "forårsaket ikke", "skapte": "skapte ikke",
    "skyldtes": "skyldtes ikke", "ble utløst av": "ble ikke utløst av",
    "ble forårsaket av": "ble ikke forårsaket av",
}
REVERSE = {"skyldtes", "ble utløst av", "ble forårsaket av"}


def clause(sentence):
    text = sentence.strip().casefold().removesuffix(".")
    forms = {phrase:(form,phrase==negative)
             for form,negative in FORMS.items() for phrase in (form,negative)}
    pattern = "|".join(sorted(forms, key=len, reverse=True))
    matches = list(re.finditer(r"(?<= )("+pattern+r")(?= )",text))
    if len(matches)!=1:
        return None
    match = matches[0]
    form,neg = forms[match.group()]
    parts = [text[:match.start()-1],text[match.end()+1:]]
    for part in parts:
        if not re.fullmatch(r"[\w-]+(?: [\w-]+)*",part) or set(part.split()) & {
            "ikke","aldri","kanskje","muligens","og","eller","trolig","om","hvis","neppe"}:
            return None
    return tuple(reversed(parts) if form in REVERSE else parts),neg


def answer(sentences, cause, effect):
    start,end = (s.strip().casefold() for s in (cause,effect))
    if not start or not end or start==end:
        return "unknown", []
    facts = defaultdict(dict)
    for i,s in enumerate(sentences):
        parsed = clause(s)
        if parsed is None:
            return "unknown", []
        edge,neg = parsed
        facts[edge][neg] = i
    direct = facts.get((start,end),{})
    if len(direct)==2:
        return "conflict", sorted(direct.values())
    if False in direct:
        return "yes", [direct[False]]
    graph = defaultdict(list)
    for (a,b),evidence in facts.items():
        if set(evidence)=={False}:
            graph[a].append((b,evidence[False]))
    queue = deque([(start,[])])
    seen = {start}
    while queue:
        node,path = queue.popleft()
        for target,i in graph[node]:
            if target==end:
                if True in direct:
                    return "conflict", path+[i,direct[True]]
                return "chain", path+[i]
            if target not in seen:
                seen.add(target)
                queue.append((target,path+[i]))
    return ("no",[direct[True]]) if True in direct else ("unknown",[])


def route(sentences, question, fallback):
    match = re.fullmatch(r"førte (.+?) til (.+)\?",question.casefold())
    if not match:
        return "model",fallback()
    return answer(sentences,*match.groups())
