"""Evaluate proposal differences without pretending lexical metrics prove insight."""
from collections import Counter
from itertools import combinations
from unicodedata import normalize
from academy_synthesis import context, assess
from pilot_language_profile import WORD
from pilot_rights_registry import fingerprint

MAX_PROPOSALS=6
NEGATION=frozenset(("ikke","ingen","intet","aldri","uten","not","never","no"))
STOP=frozenset("og eller en et den det de som i på av til for med er var har å at".split())

def words(text):
    if not isinstance(text,str) or not text.strip():
        raise ValueError("Nonempty text required")
    return tuple(m.group().casefold() for m in WORD.finditer(normalize("NFC",text)))

def compare_text(a,b):
    x,y=words(a),words(b)
    if not x or not y:
        raise ValueError("Words required")
    sx,sy=set(x)-STOP,set(y)-STOP
    overlap=len(sx&sy)/len(sx|sy) if sx|sy else 0.0
    # Negation is only a cue; scope and quoted speech can reverse its relevance.
    negation_diff=Counter(t for t in x if t in NEGATION)!=Counter(t for t in y if t in NEGATION)
    if x==y:
        signal="normalized_repetition"
    elif overlap>=0.5 and negation_diff:
        signal="possible_polarity_difference"
    elif overlap>=0.75:
        signal="high_lexical_overlap"
    elif overlap>=0.35:
        signal="partial_lexical_overlap"
    else:
        signal="low_lexical_overlap"
    return dict(signal=signal,overlap=round(overlap,4),
                negation_difference=negation_diff,
                prior_terms=len(sx),candidate_terms=len(sy),
                shared_terms=len(sx&sy),additional_terms=len(sy-sx),
                semantic_equivalence_verified=False,contradiction_verified=False,
                novelty_verified=False)

def validate_proposal(c,p):
    if (not isinstance(p,dict) or p.get("format")!="aha-synthesis-proposal-v1"
            or p.get("status")!="unreviewed_proposal"
            or p.get("context_sha256")!=fingerprint(c)
            or p.get("session_sha256")!=c["session_sha256"]
            or p.get("truth_verified") is not False
            or p.get("canonical_write") is not False
            or type(p.get("training_approved")) is not int or p["training_approved"]!=0
            or p.get("origin") not in ("rule_based","caller_generator")
            or p.get("eligible_for_local_review")!=(c["status"]=="review_ready")):
        raise ValueError("Proposal not bound to current context")
    if p.get("proposal_sha256")!=fingerprint({k:v for k,v in p.items() if k!="proposal_sha256"}):
        raise ValueError("Proposal fingerprint mismatch")
    if p.get("quality")!=assess(c,p["draft"]):
        raise ValueError("Structural assessment mismatch")

def evaluate(state,event_id,sheet,proposals):
    c=context(state,event_id,sheet)
    if not isinstance(proposals,(tuple,list)) or not 1<=len(proposals)<=MAX_PROPOSALS:
        raise ValueError("One to six proposals required")
    seen=set()
    results=[]
    for p in proposals:
        validate_proposal(c,p)
        key=p["proposal_sha256"]
        if key in seen:
            raise ValueError("Duplicate proposal identity")
        seen.add(key)
        d=p["draft"]
        comparisons=[dict(prior_id=prior["id"],**compare_text(prior["text"],d["synthesis"]))
                     for prior in c["priors"]]
        repetition=any(r["signal"]=="normalized_repetition" for r in comparisons)
        cue=any(r["signal"]=="possible_polarity_difference" for r in comparisons)
        result=dict(proposal_id=key,prior_comparisons=comparisons,
                    duplicate_text_detected=repetition,polarity_review_requested=cue,
                    disposition="repetition_review" if repetition else "polarity_review" if cue else "human_review",
                    source_anchors=p["quality"]["incoming_anchors"],
                    prior_coverage=p["quality"]["prior_coverage"],
                    novelty_verified=False,quality_winner=False)
        results.append(result)
    pairs=[dict(left=a["proposal_sha256"],right=b["proposal_sha256"],
                **compare_text(a["draft"]["synthesis"],b["draft"]["synthesis"]))
           for a,b in combinations(proposals,2)]
    return dict(format="aha-synthesis-evaluation-v1",context_sha256=fingerprint(c),
                proposals=results,pairs=pairs,winner=None,
                semantic_quality_verified=False,canonical_write=False,training_approved=0)

def summary(report):
    return dict(proposals=len(report["proposals"]),pairwise_comparisons=len(report["pairs"]),
                prior_comparisons=sum(len(r["prior_comparisons"]) for r in report["proposals"]),
                dispositions=dict(sorted(Counter(r["disposition"] for r in report["proposals"]).items())),
                semantic_quality_verified=False,canonical_write=False,training_approved=0)
