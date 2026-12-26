"""Controlled-language text-to-proof bridge; not a general Norwegian parser."""
import re
import sys
from pathlib import Path
from copy import deepcopy
# The proof parser can be imported before the Micro training module.
sys.path.append(str(Path(__file__).resolve().parents[2] / "knowledge"))
from academy_relation_curriculum import RULES, OPTIONS, proof
from pilot_rights_registry import fingerprint

# Closed grammar for the three documented synthetic styles. Full matching
# rejects negation, conditionals, quotations and unsupported extra words.
LABEL=r"([a-z]{3,32})"
A=LABEL
PATTERNS=(
 ("equivalent",False,rf"{A} og {A} er likeverdige"),
 ("opposite",False,rf"{A} er en motsetning til {A}"),
 ("subtype",False,rf"{A} er en underkategori av {A}"),
 ("related",False,rf"{A} er beslektet med {A}"),
 ("equivalent",True,rf"Betegnelsene {A} og {A} har samme betydning"),
 ("opposite",True,rf"En motsetning er oppgitt mellom {A} og {A}"),
 ("subtype",True,rf"Under kategorien {A} finner vi {A}"),
 ("related",True,rf"Det er oppgitt en beslektet forbindelse mellom {A} og {A}"),
 ("equivalent",True,rf"{A} betegner nøyaktig det samme som {A}"),
 ("opposite",True,rf"Opplysningen sier at {A} står i motsetning til {A}"),
 ("subtype",True,rf"Kategorien {A} omfatter underkategorien {A}"),
 ("related",True,rf"{A} og {A} er knyttet sammen som beslektede begreper"),
)
QUERY=(
 ("equivalent",rf"{A} og {A} har samme betydning"),
 ("opposite",rf"{A} er en motsetning til {A}"),
 ("subtype",rf"{A} er en underkategori av {A}"),
 ("related",rf"{A} er beslektet med {A}"),
)

def parse_sentence(sentence):
    matches=[]
    for relation,reverse,pattern in PATTERNS:
        m=re.fullmatch(pattern+r"\.",sentence)
        if m:
            a,b=m.groups()
            if a==b:
                raise ValueError("Self relation not supported")
            matches.append((relation,b,a) if reverse else (relation,a,b))
    if len(matches)!=1:
        raise ValueError("Unsupported or ambiguous premise")
    return matches[0]

def parse_passage(text):
    if not isinstance(text,str) or not text.strip() or len(text)>8192:
        raise ValueError("Invalid passage")
    records=[]
    pos=0
    # Every non-whitespace character must be consumed as a complete sentence.
    while pos<len(text):
        ws=re.match(r"[ \t\n\r]*",text[pos:])
        pos+=ws.end()
        if pos==len(text):
            break
        end=text.find(".",pos)
        if end<0:
            raise ValueError("Incomplete premise")
        end+=1
        quote=text[pos:end]
        fact=parse_sentence(quote)
        records.append(dict(start=pos,end=end,quote=quote,fact=list(fact)))
        if len(records)>32:
            raise ValueError("Premise limit")
        pos=end
        if pos<len(text) and not text[pos].isspace():
            raise ValueError("Missing sentence separator")
    if not records:
        raise ValueError("No premises")
    return records

def parse_question(question):
    prefix=RULES+" Følger det av opplysningene at "
    if not isinstance(question,str) or not question.startswith(prefix):
        raise ValueError("Missing controlled rule scope")
    rest=question[len(prefix):]
    for relation,pattern in QUERY:
        m=re.fullmatch(pattern+r"\?",rest)
        if m:
            a,b=m.groups()
            if a==b:
                raise ValueError("Self query")
            return relation,a,b
    raise ValueError("Unsupported query")

def solve(text,question,options):
    """Proof from text only. Unknown input abstains; never guesses missing facts."""
    if not isinstance(options,(list,tuple)) or len(options)!=2 or set(options)!=set(OPTIONS):
        raise ValueError("Invalid controlled answer alternatives")
    try:
        premises=parse_passage(text)
        query=parse_question(question)
        facts=[tuple(r["fact"]) for r in premises]
        path=proof(facts,query)
    except ValueError as exc:
        return dict(format="aha-text-proof-10.3",status="abstained",answer=None,
                    reason=str(exc),premises=[],evidence=[],world_truth_verified=False,
                    canonical_write=False)
    status="entailed" if path is not None else "not_entailed"
    result=dict(format="aha-text-proof-10.3",status=status,
                answer=list(options).index(OPTIONS[0 if path is not None else 1]),
                query=list(query),premises=premises,
                evidence=[deepcopy(premises[i]) for i in path] if path is not None else [],
                input_sha256=fingerprint(dict(text=text,question=question,options=list(options))),
                world_truth_verified=False,canonical_write=False)
    result["receipt_sha256"]=fingerprint(result)
    return result

def verify(text,question,options,receipt):
    """Replay the full parser and proof; a matching hash alone is insufficient."""
    expected=solve(text,question,options)
    if expected["status"]=="abstained" or receipt!=expected:
        raise ValueError("Proof receipt does not replay")
    return True

def gate(text,question,options,neural_answer):
    """A neural candidate cannot override a replayable scoped proof."""
    if neural_answer is not None and (type(neural_answer) is not int or neural_answer not in (0,1)):
        raise ValueError("Invalid neural candidate")
    receipt=solve(text,question,options)
    if receipt["status"]=="abstained":
        return dict(status="unsupported_text",answer=None,neural_answer=neural_answer,receipt=receipt)
    verify(text,question,options,receipt)
    if neural_answer!=receipt["answer"]:
        return dict(status="neural_disagreement" if neural_answer is not None else "neural_abstention",
                    answer=None,neural_answer=neural_answer,receipt=receipt)
    return dict(status="agreement_with_scoped_proof",answer=neural_answer,
                neural_answer=neural_answer,receipt=receipt)
