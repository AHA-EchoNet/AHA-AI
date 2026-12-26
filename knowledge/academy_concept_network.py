"""Small authored concept graph; edges are review hypotheses, not verified facts."""
from collections import Counter, deque
from copy import deepcopy
from pilot_rights_registry import fingerprint
from pilot_quality_audit import digest
from academy_context_language import prepare as context_prepare, summary as context_summary
from academy_semantic_contrast import SOURCES, build as exercise_bank

FORMAT = "aha-concept-network-v1"
# Separate concept senses from lexical forms; domain tags are curricular routes.
NODES = (
    ("formation-cultural","Dannelse: kulturell utvikling","pedagogy",("dannelse",)),
    ("formation-process","Dannelse: tilblivelse","language",("dannelse",)),
    ("education","Utdanning","pedagogy",()),
    ("knowledge","Kunnskap","epistemology",()),
    ("culture","Kultur","history",()),
    ("social-norm","Sosial norm","sociology",()),
    ("status","Sosial posisjon","sociology",("stand","byrd")),
    ("condition","Tilstand","language",("stand",)),
    ("honour-recognition","Ære: anerkjennelse","ethics",("ære",)),
    ("honour-verb","Ære: hedre","language",("ære",)),
    ("dignity","Verdighet","ethics",()),
    ("virtue","Dyd","ethics",("dyd",)),
    ("obligation-contract","Avtalt forpliktelse","law",("pligt","plikt")),
    ("obligation-moral","Moralsk forpliktelse","ethics",("pligt","plikt")),
    ("obligation","Forpliktelse","ethics",()),
    ("responsibility","Ansvar","ethics",()),
    ("ability","Evne","psychology",("kunde",)),
    ("possibility","Mulighet","language",("kunde",)),
    ("customer","Kjøper","economics",("kunde",)),
    ("modality","Modalitet","language",()),
    ("calm","Ro","psychology",()),
    ("unease","Uro","psychology",()),
    ("discipline","Disiplin","pedagogy",("tugt",)),
    ("need","Behov","psychology",("tarv",)),
    ("interest","Interesse","economics",("tarv",)),
    ("belonging","Tilhørighet","sociology",("hjem",)),
    ("dwelling","Bolig","sociology",("hjem",)),
)
# All authored edges remain hypotheses for review, including narrower senses.
# Only broader is traversable for a candidate hierarchy; no entailment follows.
EDGES = (
    ("formation-cultural","related","education","Hvordan kan utdanning bidra til dannelse?"),
    ("formation-cultural","related","knowledge","Er kunnskap tilstrekkelig for dannelse?"),
    ("formation-cultural","related","culture","Hvilke kulturelle idealer uttrykkes?"),
    ("formation-cultural","related","social-norm","Hvilke normer påvirker hva som kalles dannelse?"),
    ("formation-cultural","contrast","formation-process","Gjelder ordet utvikling av en person eller at noe oppstår?"),
    ("status","related","social-norm","Hvilke normer knyttes til sosial posisjon?"),
    ("status","contrast","condition","Gjelder stand rang eller tilstand?"),
    ("honour-recognition","related","dignity","Skiller teksten anseelse fra verdighet?"),
    ("honour-recognition","related","social-norm","Hvem tildeler anerkjennelse?"),
    ("honour-recognition","contrast","honour-verb","Er ære et substantiv eller et verb?"),
    ("virtue","related","social-norm","Hvem definerer den moralske normen?"),
    ("virtue","related","obligation-moral","Er en karakteregenskap det samme som en plikt?"),
    ("obligation-contract","broader","obligation","Hvilke avtalte forpliktelser omtales?"),
    ("obligation-moral","broader","obligation","Hvilke moralske forpliktelser omtales?"),
    ("obligation-contract","contrast","obligation-moral","Er kilden en avtale eller en moralsk vurdering?"),
    ("obligation","related","responsibility","Hvordan skilles plikt fra ansvar?"),
    ("ability","broader","modality","Undersøk hvordan evne uttrykkes grammatisk."),
    ("possibility","broader","modality","Undersøk hvordan mulighet uttrykkes grammatisk."),
    ("ability","contrast","possibility","Er utsagnet en ferdighet eller en mulighet?"),
    ("ability","contrast","customer","Er kunde en verbalform eller et substantiv?"),
    ("possibility","contrast","customer","Er kunde modalitet eller en kjøper?"),
    ("calm","contrast","unease","Gjelder motsetningen følelser eller bevegelse?"),
    ("discipline","related","education","Hvilken pedagogisk praksis beskrives?"),
    ("discipline","related","social-norm","Hvilke normer begrunner disiplinen?"),
    ("need","related","interest","Er det behov eller interesser som omtales?"),
    ("belonging","related","dwelling","Er hjem fysisk sted eller sosial tilhørighet?"),
    ("belonging","related","culture","Hvilken kulturell tilhørighet uttrykkes?"),
    ("status","related","honour-recognition","Hvordan henger anseelse og rang sammen i teksten?"),
)
EXERCISE_SENSE = {
    "kunde-verb":"ability", "kunde-noun":"customer",
    "stand-condition":"condition","stand-rank":"status",
    "aere-verb":"honour-verb","aere-noun":"honour-recognition",
    "plikt-law":"obligation-contract","plikt-moral":"obligation-moral",
    "dannelse-process":"formation-process","dannelse-culture":"formation-cultural",
    "rolig-synonym":"calm","rolig-antonym":"calm",
    "kunne-ability":"ability","kunne-possibility":"possibility",
    "stand-uncertain":None,"aere-uncertain":None,
}
LOOKUPS = {"dannelse":("dannelse",),"stand":("stand",),"ære":("ære",),
           "pligt":("plikt",),"plikt":("plikt",),"kunde":("kunne","kunde")}

def validate(graph):
    if graph["format"] != FORMAT:
        raise ValueError("Invalid graph format")
    nodes = graph["nodes"]
    ids = {n["id"] for n in nodes}
    if len(ids) != len(nodes):
        raise ValueError("Duplicate concept")
    for node in nodes:
        if not node["id"] or not node["label"] or not node["domain"]:
            raise ValueError("Empty concept")
    broader = {i:[] for i in ids}
    seen = set()
    for e in graph["edges"]:
        a,b,r = e["source"],e["target"],e["relation"]
        key = (a,b,r) if r=="broader" else (*sorted((a,b)),r)
        if (a not in ids or b not in ids or a==b or key in seen
                or r not in {"broader","related","contrast"}
                or e["status"]!="authored_hypothesis" or not e["question"]):
            raise ValueError("Invalid relationship")
        seen.add(key)
        if r=="broader":
            broader[a].append(b)
    for start in ids:
        todo = list(broader[start])
        visited = set()
        while todo:
            target = todo.pop()
            if target==start:
                raise ValueError("Cyclic broader relation")
            if target not in visited:
                visited.add(target)
                todo.extend(broader[target])
    return True

def build():
    graph = dict(format=FORMAT,
        nodes=[dict(id=i,label=l,domain=d,forms=list(f)) for i,l,d,f in NODES],
        edges=[dict(source=a,relation=r,target=b,question=q,status="authored_hypothesis")
               for a,r,b,q in EDGES],
        verified_claims=0,training_approved=0,training_started=False)
    validate(graph)
    return graph

def candidates(form, graph=None):
    graph = build() if graph is None else graph
    validate(graph)
    return sorted(n["id"] for n in graph["nodes"] if form.casefold() in n["forms"])

def explore(start, *, max_hops=2, relation=None):
    """Bounded navigation; related/contrast are symmetric, broader directional.
    Paths are inspection suggestions, never inferred relations or proof."""
    graph=build()
    ids={n["id"] for n in graph["nodes"]}
    if (start not in ids or type(max_hops) is not int or not 0<=max_hops<=3
            or relation not in {None,"broader","related","contrast"}):
        raise ValueError("Invalid graph query")
    links={i:[] for i in ids}
    for e in graph["edges"]:
        if relation is not None and e["relation"]!=relation:
            continue
        links[e["source"]].append((e["target"],e))
        if e["relation"]!="broader":
            links[e["target"]].append((e["source"],e))
    paths={start:[]}
    todo=deque([start])
    while todo:
        current=todo.popleft()
        if len(paths[current])>=max_hops:
            continue
        for target,edge in sorted(links[current],key=lambda p:(p[0],p[1]["relation"])):
            if target not in paths:
                paths[target]=paths[current]+[dict(from_id=current,to_id=target,edge=deepcopy(edge))]
                todo.append(target)
    return [dict(target=t,path=paths[t],inferred_claim=False)
            for t in sorted(paths) if t!=start]

def exercise_links():
    bank=exercise_bank()
    ids={n["id"] for n in build()["nodes"]}
    if set(EXERCISE_SENSE)!={p["id"] for p in bank["prompts"]}:
        raise ValueError("Exercise coverage changed")
    out=[]
    for prompt in bank["prompts"]:
        key=prompt["id"]
        sense=EXERCISE_SENSE[key]
        if sense is not None and sense not in ids:
            raise ValueError("Unknown exercise sense")
        if (prompt["relation"]=="insufficient_context")!=(sense is None):
            raise ValueError("Uncertainty must be preserved")
        out.append(dict(exercise_id=key,sense_id=sense,origin="authored_fixture",
                        historical_claim_verified=False))
    return out

def prepare(sheet):
    study=context_prepare(sheet)
    context_summary(study)
    graph=build()
    rows=[]
    for row in study["rows"]:
        matches=[]
        for a in row["annotations"]:
            senses=candidates(a["original"],graph)
            if not senses:
                continue
            matches.append(dict(start=a["start"],end=a["end"],original=a["original"],
                candidate_senses=senses,selected_sense=None,
                modern_dictionary_urls=[SOURCES[k] for k in LOOKUPS.get(a["original"].casefold(),())],
                evidence_spans=[],historical_evidence=[],decision="pending",
                historical_claim_verified=False,rights_checked=False))
        if matches:
            rows.append(dict(source=deepcopy(row["source"]),original_text=row["original_text"],
                             annotations=matches,training_approved=False))
    return dict(format="aha-concept-review-v1",graph_sha256=fingerprint(graph),
                source_worksheet_sha256=fingerprint(sheet),rows=rows,
                training_approved=0,training_started=False)

def summary(study):
    graph=build()
    if study["format"]!="aha-concept-review-v1" or study["graph_sha256"]!=fingerprint(graph):
        raise ValueError("Unexpected review graph")
    counts=Counter()
    for row in study["rows"]:
        text=row["original_text"]
        if digest(text)!=row["source"]["passage_sha256"]:
            raise ValueError("Source text changed")
        for a in row["annotations"]:
            if (text[a["start"]:a["end"]]!=a["original"]
                    or a["candidate_senses"]!=candidates(a["original"],graph)
                    or a["selected_sense"] is not None or a["decision"]!="pending"
                    or a["historical_claim_verified"] or a["rights_checked"]):
                raise ValueError("Expected pending candidate")
            counts["occurrences"]+=1
            counts["ambiguous"]+=len(a["candidate_senses"])>1
    links=exercise_links()
    domains={n["id"]:n["domain"] for n in graph["nodes"]}
    return dict(concepts=len(graph["nodes"]),relations=len(graph["edges"]),
                relation_types=dict(sorted(Counter(e["relation"] for e in graph["edges"]).items())),
                domains=len(set(domains.values())),
                cross_domain_relations=sum(domains[e["source"]]!=domains[e["target"]] for e in graph["edges"]),
                authored_exercise_links=len(links),unresolved_exercises=sum(x["sense_id"] is None for x in links),
                authentic_passages=len(study["rows"]),authentic_occurrences=counts["occurrences"],
                ambiguous_occurrences=counts["ambiguous"],verified_claims=0,
                training_approved=0,training_started=False)
