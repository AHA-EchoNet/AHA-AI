"""A conservative lexical guard for controlled paired questions."""
import re


def relevant(text,cause,effect):
    # Approximate inflection with a five-letter prefix. No semantic matching.
    words = re.findall(r"[^\W\d_]+",text.casefold())
    return any(w.startswith(term[:5]) for term in (cause.casefold(),effect.casefold())
               for w in words if len(term)>=5)


def guard(label,text,cause,effect):
    return label if relevant(text,cause,effect) else 2
