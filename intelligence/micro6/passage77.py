"""Evidence first. Frozen model votes never override the source."""
import hashlib
import json
from pathlib import Path
import re
import sys
from evidence76 import clause, answer
from check76 import CASES

HEDGE = re.compile(r"\b(kanskje|trolig|muligens|kan|kunne|neppe|ifølge|eller|angivelig|omstridt|sannsynligvis|visstnok)\b",re.I)


def inspect(text, cause, effect):
    facts, refs, uncertain = [], [], []
    terms = (cause.casefold(),effect.casefold())
    for m in re.finditer(r'\S.*?(?:[.!?](?=\s+[A-ZÆØÅ]|\s*$)|$)',text,re.S):
        sentence = m.group()
        ref = dict(start=m.start(),end=m.end(),quote=sentence)
        if HEDGE.search(sentence) or not clause(sentence):
            if all(t in sentence.casefold() for t in terms):
                uncertain.append(ref)
            continue
        facts.append(sentence)
        refs.append(ref)
    status,indices = answer(facts,*terms)
    if uncertain and status!="conflict":
        status = "uncertain"
    return dict(status=status,evidence=[refs[i] for i in indices]+uncertain)


def sources(doc):
    if isinstance(doc,dict):
        for key,value in doc.items():
            if key=="breaks" and isinstance(value,list) and all(isinstance(s,str) for s in value):
                yield " ".join(value)
            else:
                yield from sources(value)
    elif isinstance(doc,list):
        for item in doc:
            yield from sources(item)


def evaluate(root,frozen):
    from aha_tokenizer import load
    from causal73 import observe
    from reference72 import read_weights
    here = Path(__file__).parent
    file = frozen/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    models = {k:read_weights(frozen/k/"micro-best.pt",v["sha256"])
              for k,v in json.loads((here/"results72.json").read_text())["seeds"].items()}
    results = []
    for path,a,v,b in CASES:
        doc = json.loads((root/"data/places"/path).read_text())
        text = doc.get("popupDesc") or next(t for t in sources(doc) if a in t)
        expected = f"{a} {v} {b}."
        for x,y,label in ((a,b,"yes"),(b,a,"unknown")):
            result = inspect(text,x,y)
            if result["status"]!=label or (label=="yes" and result["evidence"][0]["quote"]!=expected):
                raise ValueError((path,result))
            if label=="yes":
                context = result["evidence"][0]["quote"]
            q = f"Førte {x} til {y}?"
            # Matched diagnostic context for both directions, including unsupported reverse.
            votes = {k:bool(observe(tok,w,context+" "+q)[1]) for k,w in models.items()}
            results.append(dict(path=path,chars=len(text),question=q,votes=votes,**result))
    return results


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1]),Path(sys.argv[2])),indent=2,ensure_ascii=False))
