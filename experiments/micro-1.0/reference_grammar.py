"""Pure-Python controlled-list grammar shared by the reference experiment and local reader."""
import random
import re
from dataclasses import dataclass

# The classes are explicit semantic/grammatical annotations of these
# fictional noun phrases, not inferred personal characteristics.
CLASSES=("han","hun","den","det","de")
LEXICON={
    "train":{
        "han":("gutten","mannen","far"),
        "hun":("jenta","kvinnen","mor"),
        "den":("bilen","vesken","stolen"),
        "det":("huset","bordet","kartet"),
        "de":("barna","bøkene","hundene"),
    },
    "validation":{
        "han":("broren","onkelen"),
        "hun":("søsteren","tanten"),
        "den":("koppen","flasken"),
        "det":("skapet","brevet"),
        "de":("elevene","sekkene"),
    },
    "test":{
        "han":("bestefaren","sønnen"),
        "hun":("bestemoren","datteren"),
        "den":("bollen","nøkkelen"),
        "det":("glasset","kruset"),
        "de":("gjestene","kattene"),
    },
}
CLASS_OF={noun:kind for vocab in LEXICON.values()
          for kind,nouns in vocab.items() for noun in nouns}
# Deliberately not a general-purpose text parser. Anchors are parsed from
# explicit inventory sentences; unsupported constructions abstain.
FORMS={
    "train":("Først nevnes {a}. Deretter nevnes {b}.",
             "I listen står {a} først. I listen står {b} sist."),
    "validation":("Notisen nevner {a}. Den nevner også {b}.",),
    "test":("Første oppføring er {a}. Andre oppføring er {b}.",
            "Oversikten begynner med {a}. Oversikten avsluttes med {b}."),
}
REFERENCES=CLASSES+("den første","den andre")
QUESTION=re.compile(r"Hva viser «(han|hun|den|det|de|den første|den andre)» til i denne fiktive listen\?",re.IGNORECASE)
GROUPS={"train":120,"validation":40,"test":40}
KINDS=("unique_first","unique_second","ambiguous","missing","ordinal_first","ordinal_second")

@dataclass(frozen=True)
class Case:
    group: str
    kind: str
    source: str
    question: str
    gold: int  # 0 = unresolved, 1 = first, 2 = second


def cases(split):
    rng=random.Random({"train":540,"validation":541,"test":542}[split])
    vocab=LEXICON[split]
    for i in range(GROUPS[split]):
        c=CLASSES[i%len(CLASSES)]
        other=rng.choice([k for k in CLASSES if k!=c])
        a,b=rng.sample(vocab[c],2)
        d=rng.choice(vocab[other])
        form=FORMS[split][i%len(FORMS[split])]
        # Counterfactual swaps keep the reference unchanged while moving
        # its antecedent. Same-class ambiguity never defaults to recency.
        for kind,first,second,ref,gold in (
            ("unique_first",a,d,c,1),
            ("unique_second",d,a,c,2),
            ("ambiguous",a,b,c,0),
            ("missing",a,b,other,0),
            ("ordinal_first",a,d,"den første",1),
            ("ordinal_second",a,d,"den andre",2),
        ):
            yield Case(f"{split}:{i}",kind,form.format(a=first,b=second),
                       f"Hva viser «{ref}» til i denne fiktive listen?",gold)


def parse(source,question):
    if not isinstance(source,str) or not isinstance(question,str) or len(source)>512 or len(question)>256:
        raise ValueError("Input outside bounded reference fixture")
    q=QUESTION.fullmatch(question.strip())
    if not q:
        raise ValueError("Unsupported reference question")
    for forms in FORMS.values():
        for form in forms:
            pattern=re.escape(form).replace(re.escape("{a}"),r"(?P<a>[^\W\d_]+)").replace(re.escape("{b}"),r"(?P<b>[^\W\d_]+)")
            m=re.fullmatch(pattern,source,re.IGNORECASE)
            if m:
                spans=(m.span("a"),m.span("b"))
                nouns=tuple(source[start:end] for start,end in spans)
                if nouns[0].casefold()==nouns[1].casefold():
                    raise ValueError("Repeated noun is outside the fixture")
                return nouns,spans,q[1].casefold()
    raise ValueError("Unsupported source construction")


def result(source,spans,index):
    if type(index) is not int or index not in (0,1,2) or len(spans)!=2:
        raise ValueError("Invalid candidate selection")
    if index==0:
        return {"status":"unresolved","answer":None,"span":None,"truth_verified":False}
    start,end=spans[index-1]
    if not 0<=start<end<=len(source):
        raise ValueError("Invalid source span")
    return {"status":"reference_candidate","answer":source[start:end],"span":(start,end),
            "truth_verified":False}


def grammar_baseline(source,question):
    """Controlled-list convention only; not general Norwegian coreference."""
    try:
        nouns,spans,ref=parse(source,question)
    except ValueError:
        return {"status":"unsupported","answer":None,"span":None,"truth_verified":False}
    classes=[CLASS_OF.get(noun.casefold()) for noun in nouns]
    if None in classes:
        return result(source,spans,0)
    if ref in ("den første","den andre"):
        index=1 if ref=="den første" else 2
    else:
        matches=[i+1 for i,c in enumerate(classes) if c==ref]
        index=matches[0] if len(matches)==1 else 0
    return result(source,spans,index)


