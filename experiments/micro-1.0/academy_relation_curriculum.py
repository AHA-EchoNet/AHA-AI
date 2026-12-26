"""Synthetic relation networks. Labels are invented; no real lexical claims."""
from collections import Counter, deque

PREFIXES={
    "train":("nav","tel","bir","som","rul","fen","dal","kir","lom","ves","pur","gil"),
    "validation":("mer","zan","tor","siv"),
    "test":("jov","hek","dif","wum","qel","bav"),
}
RELATIONS=("equivalent","opposite","subtype","related")
KINDS=("synonym_chain","antonym_symmetry","antonym_chain",
       "hierarchy_chain","hierarchy_direction","related_not_subtype")
OPTIONS=("Ja, det følger av opplysningene.","Nei, det følger ikke av opplysningene.")
RULES=("I dette konstruerte nettverket betyr likeverdig at to betegnelser "
       "har nøyaktig samme betydning. Likeverdighet er symmetrisk og transitiv. "
       "Motsetning er symmetrisk, men ikke transitiv. Underkategori er "
       "retningsbestemt og transitiv. Beslektet betyr bare en forbindelse. "
       "Bare de oppgitte relasjonene og disse reglene kan brukes.")

def proof(facts,query):
    """Return indices of supporting premises, or None (not entailed).
    Rules apply only to the stipulated synthetic relations. No mixed-edge
    inference, no inference of falsity from absence, no external graph use.
    """
    if len(query)!=3 or query[0] not in RELATIONS or query[1]==query[2]:
        raise ValueError("Invalid query")
    relation,start,end=query
    edges={}
    for index,fact in enumerate(facts):
        if len(fact)!=3 or fact[0] not in RELATIONS or fact[1]==fact[2]:
            raise ValueError("Invalid premise")
        r,a,b=fact
        if r!=relation:
            continue
        edges.setdefault(a,[]).append((b,index))
        if r in ("equivalent","opposite","related"):
            edges.setdefault(b,[]).append((a,index))
    if relation in ("opposite","related"):
        return next(([i] for target,i in edges.get(start,[]) if target==end),None)
    visited={start}
    queue=deque([(start,[])])
    while queue:
        node,path=queue.popleft()
        for target,index in edges.get(node,[]):
            if target==end:
                return path+[index]
            if target not in visited:
                visited.add(target)
                queue.append((target,path+[index]))
    return None

def sentence(fact,style):
    r,a,b=fact
    if style==0:
        return {"equivalent":f"{a} og {b} er likeverdige.",
                "opposite":f"{a} er en motsetning til {b}.",
                "subtype":f"{a} er en underkategori av {b}.",
                "related":f"{a} er beslektet med {b}."}[r]
    if style==1:
        return {"equivalent":f"Betegnelsene {b} og {a} har samme betydning.",
                "opposite":f"En motsetning er oppgitt mellom {b} og {a}.",
                "subtype":f"Under kategorien {b} finner vi {a}.",
                "related":f"Det er oppgitt en beslektet forbindelse mellom {b} og {a}."}[r]
    return {"equivalent":f"{b} betegner nøyaktig det samme som {a}.",
            "opposite":f"Opplysningen sier at {b} står i motsetning til {a}.",
            "subtype":f"Kategorien {b} omfatter underkategorien {a}.",
            "related":f"{b} og {a} er knyttet sammen som beslektede begreper."}[r]

def question(query):
    r,a,b=query
    claim={"equivalent":f"{a} og {b} har samme betydning",
           "opposite":f"{a} er en motsetning til {b}",
           "subtype":f"{a} er en underkategori av {b}",
           "related":f"{a} er beslektet med {b}"}[r]
    return "Følger det av opplysningene at "+claim+"?"

def pairs(split):
    style={"train":0,"validation":1,"test":2}[split]
    out=[]
    for i,prefix in enumerate(PREFIXES[split]):
        a,b,c,d=(prefix+s for s in ("eka","umo","ira","osa"))
        eq,op,sub,rel=RELATIONS
        # The positive and negative sides differ in one premise; negative
        # means not derivable, not necessarily false in a larger universe.
        cases=(
            ("synonym_chain",(eq,a,c),[(eq,a,b),(eq,b,c)],[(eq,a,b),(rel,b,c)]),
            ("antonym_symmetry",(op,b,a),[(op,a,b),(rel,b,c)],[(rel,a,b),(op,b,c)]),
            ("antonym_chain",(op,a,c),[(op,a,c),(op,b,c)],[(op,a,b),(op,b,c)]),
            ("hierarchy_chain",(sub,a,c),[(sub,a,b),(sub,b,c)],[(sub,a,b),(rel,b,c)]),
            ("hierarchy_direction",(sub,b,a),[(sub,b,a),(rel,a,c)],[(sub,a,b),(rel,a,c)]),
            ("related_not_subtype",(sub,a,b),[(sub,a,b),(rel,b,c)],[(rel,a,b),(rel,b,c)]),
        )
        for j,(kind,query,yes,no) in enumerate(cases):
            pid=f"relations102:{split}:{i}:{kind}"
            flip=(i+j)%2
            options=list(reversed(OPTIONS)) if flip else list(OPTIONS)
            tasks=[]
            for k,facts in enumerate((yes,no)):
                premises=list(facts)+[(rel,c,d)]
                # Alternate order independently of class.
                if (i+j)%2:
                    premises.reverse()
                text=" ".join(sentence(f,style) for f in premises)
                tasks.append(dict(id=pid+":"+str(k),pair_id=pid,kind=kind,
                    text=text,question=RULES+" "+question(query),
                    options=options.copy(),correct=k^flip,
                    facts=premises,query=query))
            out.append(dict(id=pid,kind=kind,tasks=tasks))
    return out

def flatten(ps):
    return [t for p in ps for t in p["tasks"]]

def symbolic(task):
    path=proof(task["facts"],task["query"])
    return dict(answer=task["options"].index(OPTIONS[0 if path is not None else 1]),
                evidence_indices=path,status="entailed" if path is not None else "not_entailed")

def audit():
    result={}
    ids=set()
    labels=set()
    for split,prefixes in PREFIXES.items():
        new={p+s for p in prefixes for s in ("eka","umo","ira","osa")}
        if labels&new:
            raise ValueError("Concept labels cross splits")
        labels|=new
        ps=pairs(split)
        for p in ps:
            a,b=p["tasks"]
            if p["id"] in ids or a["question"]!=b["question"] or a["options"]!=b["options"] or a["text"]==b["text"] or {a["correct"],b["correct"]}!={0,1}:
                raise ValueError("Invalid contrast pair")
            ids.add(p["id"])
            for t in (a,b):
                if symbolic(t)["answer"]!=t["correct"]:
                    raise ValueError("Inconsistent answer key")
                if not all(f[1] in new and f[2] in new for f in t["facts"]):
                    raise ValueError("Unknown concept")
        result[split]=dict(concepts=len(new),pairs=len(ps),tasks=2*len(ps),
                           kinds=dict(sorted(Counter(p["kind"] for p in ps).items())))
    return result
