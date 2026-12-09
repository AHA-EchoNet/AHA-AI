"""Local synthetic reading lab. No retrieval, neural inference or persistence."""
from reference_grammar import grammar_baseline
from role_evidence import source_answer

MODES=("reference","annotated_action")

def read(data):
    if not isinstance(data,dict) or set(data)!={"mode","source","question"}:
        raise ValueError("Exact reading request required")
    mode,source,question=(data[k] for k in ("mode","source","question"))
    if (not isinstance(mode,str) or mode not in MODES or
        not isinstance(source,str) or not isinstance(question,str) or
        not 1<=len(source)<=3000 or not 1<=len(question)<=512):
        raise ValueError("Unsupported reading request")
    base={"format":"aha-reading-lab-v1","mode":mode,"synthetic_only":True,
          "truth_verified":False,"model_called":False,"canonical_write":False,
          "answer":None,"evidence":[]}
    if mode=="reference":
        r=grammar_baseline(source,question)
        if r["status"]=="reference_candidate":
            start,end=r["span"]
            quote=source[start:end]
            if quote!=r["answer"]:
                raise ValueError("Reference span mismatch")
            return {**base,"status":"reference_candidate","answer":quote,
                    "evidence":[{"quote":quote,"span":[start,end],"kind":"original_substring"}]}
        return {**base,"status":r["status"]}
    r=source_answer(source,question)
    if r["status"]=="answered":
        if r["answer"] not in r["quote"]:
            raise ValueError("Answer outside display quote")
        # The legacy role engine removes annotation tags from its display
        # quote. Never claim offsets into the original tagged source.
        return {**base,"status":"source_candidate","answer":r["answer"],
                "evidence":[{"quote":r["quote"],"kind":"annotation_stripped_quote"}]}
    if r["status"]=="ambiguous":
        return {**base,"status":"ambiguous","evidence":[
            {"quote":q,"kind":"annotation_stripped_quote"} for q in r["quotes"]]}
    return {**base,"status":r["status"]}
