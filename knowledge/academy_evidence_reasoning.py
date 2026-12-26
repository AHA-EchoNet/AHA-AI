"""Controlled synthetic evidence assessment with replayable source receipts.

This is not a general natural-language verifier. Source provenance is
declared by the caller, not independently authenticated.
"""
import re
from collections import Counter
from copy import deepcopy
from pilot_quality_audit import digest
from pilot_rights_registry import fingerprint

FORMAT="aha-evidence-assessment-10.4"
MAX_SOURCES=64
TERM=r"[a-zæøå0-9-]{1,48}"
OBS=re.compile(rf"Observasjonen i ({TERM}) viser at ({TERM}) (er|ikke er) ({TERM})\.")
HYP=re.compile(rf"Hypotesen i ({TERM}) er at ({TERM}) (er|ikke er) ({TERM})\.")
REPORT=re.compile(rf"Rapporten fra ({TERM}) sier at ({TERM}) (er|ikke er) ({TERM})\.")

def term(x):
    if not isinstance(x,str) or re.fullmatch(TERM,x) is None:
        raise ValueError("Expected controlled identifier")
    return x

def claim(scope,subject,property_name):
    return dict(scope=term(scope),subject=term(subject),property=term(property_name))

def source(origin,locator,text):
    if not isinstance(locator,str) or not locator.strip() or len(locator)>512:
        raise ValueError("Invalid source locator")
    if not isinstance(text,str) or not text.strip() or len(text)>8192:
        raise ValueError("Invalid source text")
    body=dict(origin=term(origin),locator=locator,text=text,text_sha256=digest(text))
    return dict(id=fingerprint(body),**body)

def validate_source(row):
    if not isinstance(row,dict) or set(row)!={"id","origin","locator","text","text_sha256"}:
        raise ValueError("Invalid source schema")
    if row!=source(row["origin"],row["locator"],row["text"]):
        raise ValueError("Source identity mismatch")

def parse(row):
    validate_source(row)
    text=row["text"]
    records=[]
    pos=0
    while pos<len(text):
        pos+=re.match(r"[ \t\r\n]*",text[pos:]).end()
        if pos==len(text):
            break
        end=text.find(".",pos)
        if end<0:
            raise ValueError("Incomplete statement")
        end+=1
        quote=text[pos:end]
        matches=[(kind,p.fullmatch(quote)) for kind,p in
                 (("observation",OBS),("hypothesis",HYP),("reported",REPORT))]
        matches=[(kind,m) for kind,m in matches if m]
        if len(matches)!=1:
            raise ValueError("Unsupported statement")
        kind,m=matches[0]
        scope,subject,polarity,prop=m.groups()
        records.append(dict(source_id=row["id"],origin=row["origin"],locator=row["locator"],
            text_sha256=row["text_sha256"],start=pos,end=end,quote=quote,kind=kind,
            claim=claim(scope,subject,prop),polarity="support" if polarity=="er" else "challenge"))
        if len(records)>64:
            raise ValueError("Too many statements")
        pos=end
        if pos<len(text) and not text[pos].isspace():
            raise ValueError("Missing separator")
    if not records:
        raise ValueError("Empty statement inventory")
    return records

def project_claims(row):
    """Read-only normalized proposition projection of the existing source parser.

    Align with the Semantic Core Claim fields without assigning canonical
    entity IDs or treating the controlled grammar as general language
    understanding. Each projection retains the exact source span.
    """
    objects=[]
    for item in parse(row):
        key=item["claim"]
        polarity="positive" if item["polarity"]=="support" else "negative"
        anchor={k:item[k] for k in ("source_id","origin","locator","text_sha256","start","end","quote")}
        anchor["id"]=fingerprint(anchor)
        modality={"observation":"reported_observation","hypothesis":"hypothesis",
                  "reported":"secondary_report"}[item["kind"]]
        projection=dict(proposition=f'{key["subject"]} {"er" if polarity=="positive" else "er ikke"} {key["property"]}',
                        claim_type=item["kind"],subject_entity_or_concept=key["subject"],
                        predicate="er",object_entity_or_concept=key["property"],
                        scope=key["scope"],polarity=polarity,modality=modality,
                        confidence=None,evidence_anchor_ids=[anchor["id"]],
                        evidence_anchors=[anchor],canonical_labels_verified=False,
                        truth_verified=False,canonical_write=False)
        objects.append(dict(id=fingerprint(projection),**projection))
    return objects


def compare_source_claims(left,right,*,target=None):
    """Compare one explicitly scoped claim from each supplied source.

    A difference of scope, referent or property is not direct contradiction.
    Hypotheses and secondary reports are never promoted to observations.
    Unknown or multi-claim input requires review rather than arbitrary alignment.
    An explicit controlled target may align precisely one proposition in each
    complete source. Other propositions remain in the replayable receipt.
    """
    validate_source(left)
    validate_source(right)
    base=dict(format="aha-controlled-claim-comparison-v1",
              source_ids=[left["id"],right["id"]],claims=[],
              differing_fields=[],truth_verified=False,
              independence_verified=False,contradiction_verified=False,
              canonical_write=False,requires_review=True)
    if target is not None:
        if (not isinstance(target,dict) or set(target)!={"scope","subject","property"}
                or target!=claim(target["scope"],target["subject"],target["property"])):
            raise ValueError("Invalid target claim")
        base["selected_claim"]=deepcopy(target)
    if left["id"]==right["id"]:
        return dict(base,status="same_source")
    if (left["origin"],left["locator"])==(right["origin"],right["locator"]):
        raise ValueError("Conflicting source locator revision")
    if left["text_sha256"]==right["text_sha256"]:
        return dict(base,status="same_source_text")
    try:
        a,b=project_claims(left),project_claims(right)
    except ValueError:
        return dict(base,status="unsupported_source")
    if target is None:
        if len(a)!=1 or len(b)!=1:
            return dict(base,status="ambiguous_claim_inventory")
    else:
        def matches(p):
            return (p["scope"]==target["scope"]
                    and p["subject_entity_or_concept"]==target["subject"]
                    and p["predicate"]=="er"
                    and p["object_entity_or_concept"]==target["property"])
        selected_a=[p for p in a if matches(p)]
        selected_b=[p for p in b if matches(p)]
        base["out_of_target_claim_counts"]=[len(a)-len(selected_a),len(b)-len(selected_b)]
        if not selected_a or not selected_b:
            return dict(base,status="target_not_present_in_both_sources")
        if len(selected_a)!=1 or len(selected_b)!=1:
            return dict(base,status="ambiguous_target_claim")
        a,b=selected_a,selected_b
    a,b=a[0],b[0]
    base["claims"]=[a,b]
    fields=("subject_entity_or_concept","predicate","object_entity_or_concept","scope","modality","polarity")
    base["differing_fields"]=[key for key in fields if a[key]!=b[key]]
    if any(a[k]!=b[k] for k in fields[:3]):
        return dict(base,status="different_claim")
    if a["scope"]!=b["scope"]:
        return dict(base,status="different_scope")
    if a["modality"]!=b["modality"]:
        return dict(base,status="different_epistemic_status")
    if a["modality"]!="reported_observation":
        return dict(base,status="unverified_claims")
    target=claim(a["scope"],a["subject_entity_or_concept"],a["object_entity_or_concept"])
    receipt=assess(target,[left,right])
    verify(target,[left,right],receipt)
    return dict(base,status=("opposed_reported_observations" if receipt["status"]=="conflicting_observations"
                             else "same_recorded_proposition"),
                assessment=receipt)
    

def assess(target,sources):
    if not isinstance(target,dict) or set(target)!={"scope","subject","property"} or target!=claim(target["scope"],target["subject"],target["property"]):
        raise ValueError("Invalid target claim")
    if not isinstance(sources,(list,tuple)) or len(sources)>MAX_SOURCES:
        raise ValueError("Source limit exceeded")
    seen=set()
    locators=set()
    records=[]
    unsupported=[]
    for row in sources:
        validate_source(row)
        key=(row["origin"],row["locator"])
        if row["id"] in seen or key in locators:
            raise ValueError("Repeated source or conflicting locator revision")
        seen.add(row["id"])
        locators.add(key)
        try:
            records.extend(parse(row))
        except ValueError as exc:
            unsupported.append(dict(source_id=row["id"],reason=str(exc)))
    matched=[r for r in records if r["claim"]==target]
    observations=[r for r in matched if r["kind"]=="observation"]
    groups={}
    for r in observations:
        groups.setdefault(r["origin"],set()).add(r["polarity"])
    support=sorted(k for k,v in groups.items() if "support" in v)
    challenge=sorted(k for k,v in groups.items() if "challenge" in v)
    if support and challenge:
        status="conflicting_observations"
    elif unsupported:
        status="incomplete_review"
    elif support:
        status="reported_support"
    elif challenge:
        status="reported_challenge"
    else:
        status="insufficient_observations"
    result=dict(format=FORMAT,claim=deepcopy(target),status=status,
        source_ids=sorted(seen),observations=observations,
        support_origins=support,challenge_origins=challenge,
        within_origin_conflicts=sorted(set(support)&set(challenge)),
        hypotheses=[r for r in matched if r["kind"]=="hypothesis"],
        secondary_reports=[r for r in matched if r["kind"]=="reported"],
        out_of_scope_statements=len(records)-len(matched),unsupported_sources=unsupported,
        provenance_verified=False,independence_verified=False,truth_verified=False,
        canonical_write=False,training_approved=0)
    # Preserve source ordering as part of the receipt and replay.
    result["input_sha256"]=fingerprint(dict(claim=target,sources=list(sources)))
    result["receipt_sha256"]=fingerprint(result)
    return result

def verify(target,sources,receipt):
    if receipt!=assess(target,sources):
        raise ValueError("Evidence receipt does not replay")
    return True

def compare(target,prior_sources,new_sources,prior_receipt):
    """Pure comparison of an append-only source inventory, not a truth revision."""
    verify(target,prior_sources,prior_receipt)
    before={r["id"]:r for r in prior_sources}
    after={r["id"]:r for r in new_sources}
    if not set(before)<=set(after) or any(after[k]!=v for k,v in before.items()):
        raise ValueError("Existing sources must be preserved")
    next_receipt=assess(target,new_sources)
    return dict(format="aha-evidence-revision-10.4",
        previous_receipt_sha256=prior_receipt["receipt_sha256"],
        previous_status=prior_receipt["status"],current_status=next_receipt["status"],
        new_source_ids=sorted(set(after)-set(before)),
        previous_observation_ids=sorted({r["source_id"] for r in prior_receipt["observations"]}),
        receipt=next_receipt,revision_proposed=prior_receipt["status"]!=next_receipt["status"],
        truth_verified=False,canonical_write=False,training_approved=0)

def summary(receipt):
    return dict(status=receipt["status"],sources=len(receipt["source_ids"]),
                observations=len(receipt["observations"]),support_origins=len(receipt["support_origins"]),
                challenge_origins=len(receipt["challenge_origins"]),hypotheses=len(receipt["hypotheses"]),
                secondary_reports=len(receipt["secondary_reports"]),
                unsupported_sources=len(receipt["unsupported_sources"]),
                truth_verified=False,independence_verified=False,training_approved=0)
