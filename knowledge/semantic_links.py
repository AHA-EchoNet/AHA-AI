"""Reviewed semantic connections between frozen AHA retrieval records."""
import argparse
import json
import os
import re
from decimal import Decimal
from itertools import combinations
from urllib.parse import quote, urlparse
from pathlib import Path

from knowledge import clean, citations, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH
from knowledge_graph import load_rows, build_graph, sha

RELATIONS={"explains","example_of","prerequisite_for","contrasts_with","related_to"}
SYMMETRIC={"contrasts_with","related_to"}


def rationale_sources(urls):
    if not isinstance(urls,list) or not urls or len(urls)>20:
        raise ValueError("Expected 1..20 rationale source URLs")
    result=[]
    for url in urls:
        url=clean(url)
        parsed=urlparse(url)
        if (parsed.scheme!="https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or any(c.isspace() for c in url)):
            raise ValueError("Invalid rationale source URL")
        result.append(url)
    if len(set(result))!=len(result):
        raise ValueError("Duplicate rationale source URL")
    return sorted(result)


def validate_links(bundle, corpus_id, records):
    return _validate_links(bundle, corpus_id, records, pending_local=False)


def validate_pending_local_links(bundle, corpus_id, records):
    """Structural binding only; never qualifies a pending relation as reviewed."""
    return _validate_links(bundle, corpus_id, records, pending_local=True)


def pending_investigation(value):
    """Validate an explicitly hypothetical editorial analysis, never a source claim."""
    if not isinstance(value,dict) or set(value)!={"scenario","alternatives","discriminator","limit"}:
        raise ValueError("Invalid local investigation shape")
    def plain(text):
        if (not isinstance(text,str) or not 20<=len(text)<=700 or text!=text.strip()
                or any(c in text for c in "<>\n\r") or clean(text)!=text):
            raise ValueError("Expected bounded original editorial text")
        return text
    alternatives=value["alternatives"]
    if not isinstance(alternatives,list) or len(alternatives)!=2:
        raise ValueError("Exactly two possible explanations required")
    for item in alternatives:
        if not isinstance(item,dict) or set(item)!={"hypothesis","observation"}:
            raise ValueError("Invalid hypothetical alternative")
        plain(item["hypothesis"]);plain(item["observation"])
    if len({a["hypothesis"].casefold() for a in alternatives})!=2 or len({a["observation"].casefold() for a in alternatives})!=2:
        raise ValueError("Two distinct alternatives and observations required")
    return {"scenario":plain(value["scenario"]),"alternatives":alternatives,
            "discriminator":plain(value["discriminator"]),"limit":plain(value["limit"])}


EVIDENCE_ASSESSMENT_CLASSES={"revision","different_method","different_definition","unresolved_tension"}

def pending_evidence_assessment(value, endpoints, records):
    """An explicitly scoped editorial comparison of actual reviewed passages.
    This checks binding and shape, not independent truth or a causal conclusion.
    """
    required={"classification","observations","comparison","revision","limit","next_check"}
    if not isinstance(value,dict) or set(value)!=required or value["classification"] not in EVIDENCE_ASSESSMENT_CLASSES:
        raise ValueError("Invalid pending evidence assessment")
    def plain(text):
        if (not isinstance(text,str) or not 20<=len(text)<=900 or text!=text.strip()
                or any(c in text for c in "<>\n\r") or clean(text)!=text):
            raise ValueError("Expected bounded editorial assessment")
        return text
    observations=value["observations"]
    if not isinstance(observations,list) or len(observations)!=2:
        raise ValueError("Two attributed source observations required")
    seen=set()
    for item in observations:
        if (not isinstance(item,dict) or set(item)!={"record_id","statement","source_revision"}
                or item["record_id"] not in endpoints or item["record_id"] in seen):
            raise ValueError("Observation must bind both distinct endpoints")
        rid=item["record_id"];seen.add(rid);row=records[rid];text=row["text"];statement=plain(item["statement"])
        # Only a full sentence from each audited paragraph, not a text fragment.
        sentences=[part+"." for part in text.rstrip(".").split(". ")]
        if statement not in sentences:
            raise ValueError("Observation must preserve one complete exact source-note sentence")
        refs=citations(row)
        if not refs or any(c["source"]["revision"]!=item["source_revision"] or
                c.get("origin",{}).get("local_editorial_summary",{}).get("reviewed_paragraph") is not True for c in refs):
            raise ValueError("Observation must bind all exact reviewed source revisions")
    return {"classification":value["classification"],"observations":observations,
            **{k:plain(value[k]) for k in ("comparison","revision","limit","next_check")}}


def pending_evidence_update(value, endpoints, records, prior):
    """Bind a third separately attributed reviewed note to the existing pair.
    This is a pending editorial update, not an acquired or confirmed new fact.
    """
    required={"record_id","statement","source_revision","text_sha256","source_urls",
              "comparison","what_changes","what_remains","next_check"}
    if not prior or not isinstance(value,dict) or set(value)!=required:
        raise ValueError("Evidence update requires a prior assessment")
    rid=value["record_id"]
    if not isinstance(rid,str) or rid in endpoints or rid not in records:
        raise ValueError("Third distinct evidence record required")
    row=records[rid];auth=row.get("authorization")
    if (row.get("use_scope")!=LOCAL_RETRIEVAL_SCOPE or row.get("split")!=LOCAL_RETRIEVAL_SCOPE
            or row.get("kind")!="subject" or not isinstance(auth,dict)
            or set(auth)!=set(LOCAL_RETRIEVAL_AUTH)
            or any(auth.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items())):
        raise ValueError("Third note must be reviewed local-only")
    refs=citations(row);urls={c["source"]["url"] for c in refs}
    original_urls={c["source"]["url"] for i in endpoints for c in citations(records[i])}
    if not refs or not urls.isdisjoint(original_urls) or set(rationale_sources(value["source_urls"]))!=urls:
        raise ValueError("Third note must bind distinct exact sources")
    if (sha(row["text"].encode())!=value["text_sha256"]
            or not all(c["source"]["revision"]==value["source_revision"] and
                       c.get("origin",{}).get("local_editorial_summary",{}).get("reviewed_paragraph") is True for c in refs)):
        raise ValueError("Third source text or revision changed")
    def plain(text):
        if (not isinstance(text,str) or not 20<=len(text)<=900 or text!=text.strip()
                or any(c in text for c in "<>\n\r") or clean(text)!=text):
            raise ValueError("Expected bounded editorial update")
        return text
    statement=plain(value["statement"])
    if statement not in [part+"." for part in row["text"].rstrip(".").split(". ")]:
        raise ValueError("Third observation must be an exact full sentence")
    return {**value,"source_urls":sorted(urls),
            **{k:plain(value[k]) for k in ("comparison","what_changes","what_remains","next_check")}}


# These are explicit editorial measurement annotations, not autonomously
# discovered quantities. Only the arithmetic is computed by the engine.
# Restrict numeric lexical forms and unit spellings; no implicit conversions.
NUMERIC_UNITS={
    "billion_people":("milliarder","milliarder mennesker"),
    "celsius_difference":("grader","grader Celsius","°C"),
    "km_s_mpc":("kilometer per sekund per megaparsek","km/s/Mpc"),
    "people":("personer","mennesker"),
    "percent":("prosent","%"),
    "percentage_points":("prosentpoeng",),
    "square_kilometer":("kvadratkilometer","km²"),
}
NUMERIC_LABELS={"billion_people":"milliarder mennesker","celsius_difference":"grader Celsius",
                "km_s_mpc":"km/s/Mpc","people":"personer","percent":"prosentpoeng","percentage_points":"prosentpoeng","square_kilometer":"kvadratkilometer"}
NUMERIC_KINDS={"projection","measurement","estimate"}

def pending_numeric_observations(value, endpoints, records, assessment, update):
    """Bind each value to the already replayed exact sentence and source.
    The annotation defines comparability; this validates shape and arithmetic,
    not the editor's semantic interpretation, factual truth or statistical
    independence. No values are extracted from arbitrary unreviewed passages.
    """
    if not assessment or not isinstance(value,list) or len(value) not in (2,3):
        raise ValueError("Numeric observations require existing scoped assessment")
    expected={o["record_id"]:o for o in assessment["observations"]}
    if len(value)==3:
        if not update: raise ValueError("Third numeric observation requires reviewed third evidence")
        expected[update["record_id"]]=update
    required={"record_id","span","start","end","unit","quantity","target","reference","kind","method","version","precision"}
    seen=set();result=[]
    for item in value:
        if not isinstance(item,dict) or set(item)!=required:
            raise ValueError("Expected exact numeric annotation fields")
        rid=item["record_id"]
        if not isinstance(rid,str) or rid not in expected or rid in seen:
            raise ValueError("Numeric annotation must bind each distinct source")
        seen.add(rid);statement=expected[rid]["statement"]
        if type(item["start"]) is not int or type(item["end"]) is not int or not 0<=item["start"]<item["end"]<=len(statement):
            raise ValueError("Numeric span out of range")
        span=item["span"]
        if not isinstance(span,str) or statement[item["start"]:item["end"]]!=span or statement.count(span)!=1:
            raise ValueError("Numeric span must bind exact unique text")
        # Do not accept cropped digits or unit prefixes (e.g. 1 from 11).
        start,end=item["start"],item["end"]
        if (start and (statement[start-1].isalnum() or statement[start-1] in ".,+-−")) or (end<len(statement) and (statement[end].isalnum() or statement[end] in "+-−")):
            raise ValueError("Numeric span must have complete token boundaries")
        unit=item["unit"]
        if not isinstance(unit,str) or unit not in NUMERIC_UNITS or not isinstance(item["kind"],str) or item["kind"] not in NUMERIC_KINDS or item["precision"] not in ("reported_point","rounded"):
            raise ValueError("Unsupported reported unit or measurement kind")
        # An exact span must not begin in the middle of a space-grouped number.
        if start and re.search(r"\d[ \u00a0\u202f]$",statement[:start]):
            raise ValueError("Numeric span begins inside a grouped number")
        number=(r"(?:0|[1-9][0-9]{0,11}|[1-9][0-9]{0,2}(?: [0-9]{3}){1,3})"
                if unit=="square_kilometer" else r"(?:0|[1-9][0-9]{0,11})")
        match=re.fullmatch(r"(-?"+number+r"(?:[,.][0-9]{1,6})?) ("+"|".join(re.escape(u) for u in NUMERIC_UNITS[unit])+")",span)
        if not match:raise ValueError("Expected complete reported number and unit")
        for k in ("quantity","target","reference","method","version"):
            v=item[k]
            if not isinstance(v,str) or not 1<=len(v)<=200 or v!=v.strip() or clean(v)!=v or any(c in v for c in "<>\r\n"):
                raise ValueError("Explicit bounded numeric meaning and scope required")
        # Source identity is inherited, never client-supplied.
        result.append({**item,"value":format(Decimal(match.group(1).replace(" ","").replace(",",".")),"f"),
                       "statement":statement,"source_revision":expected[rid]["source_revision"],
                       "source_urls":sorted(c["source"]["url"] for c in citations(records[rid]))})
    if seen!=set(expected):raise ValueError("Missing exact numeric source observation")
    return sorted(result,key=lambda x:x["record_id"])

def numeric_comparison(observations):
    """Reported point-value differences only; no uncertainty inference."""
    if not observations or len(observations) not in (2,3):
        return None
    pairs=[]
    fields=("quantity","target","reference","unit","kind")
    for a,b in combinations(observations,2):
        mismatch=[k for k in fields if a[k]!=b[k]]
        item={"from":a["record_id"],"to":b["record_id"],"comparable":not mismatch,"mismatch":mismatch}
        if not mismatch:
            diff=Decimal(b["value"])-Decimal(a["value"])
            # Preserve stated precision rather than inventing extra decimals.
            item.update(signed_difference=format(diff,"f"),absolute_difference=format(abs(diff),"f"),
                        unit=a["unit"],unit_label=({"people":"person","billion_people":"milliard mennesker","celsius_difference":"grad Celsius"}.get(a["unit"],NUMERIC_LABELS[a["unit"]]) if abs(diff)==1 else NUMERIC_LABELS[a["unit"]]),
                        different_methods=a["method"]!=b["method"],
                        different_versions=a["version"]!=b["version"],
                        approximate=a["precision"]=="rounded" or b["precision"]=="rounded")
        pairs.append(item)
    return {"observations":observations,"pairs":pairs,"status":"pending_local_review","approved":False,
            "limit":"Bare aritmetiske forskjeller mellom rapporterte punktverdier med samme annoterte målegrunnlag. Ulike metoder og utgaver kan gi ulike anslag. Dette viser ikke årsak, statistisk signifikans, faktisk endring eller at én kilde er riktig."}


def _validate_links(bundle, corpus_id, records, *, pending_local):
    if (bundle["format"]!="aha-semantic-links-v1" or bundle["corpus_id"]!=corpus_id
            or not isinstance(bundle["links"],list)):
        raise ValueError("Semantic bundle must match the pinned corpus")
    if pending_local and (set(bundle)!={"format","corpus_id","links"} or len(bundle["links"])>200):
        raise ValueError("Invalid bounded local proposal bundle")
    result=[]
    ids=set()
    keys=set()
    for link in bundle["links"]:
        ident=clean(link["id"])
        left,right=clean(link["from"]),clean(link["to"])
        relation=link["relation"]
        if ident in ids or left==right or relation not in RELATIONS:
            raise ValueError("Duplicate, reflexive or unsupported link")
        ids.add(ident)
        if left not in records or right not in records:
            raise ValueError("Both endpoints must be retrieval records")
        if relation in SYMMETRIC and right<left:
            left,right=right,left
        key=(left,relation,right)
        if key in keys:
            raise ValueError("Duplicate semantic relation")
        keys.add(key)
        if pending_local:
            if (link.get("approved") is not False or link.get("reviewer")!=""
                    or relation not in SYMMETRIC
                    or set(link)-{"investigation","evidence_assessment","evidence_update","numeric_observations"}!={"id","from","to","relation","approved","reviewer","rationale","rationale_source_urls","evidence"}):
                raise ValueError("Expected explicitly unapproved local relation")
            for rid in (left,right):
                row=records[rid];auth=row.get("authorization")
                if (row.get("use_scope")!=LOCAL_RETRIEVAL_SCOPE or row.get("split")!=LOCAL_RETRIEVAL_SCOPE
                        or not isinstance(auth,dict) or set(auth)!=set(LOCAL_RETRIEVAL_AUTH)
                        or any(auth.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items())
                        or row.get("kind")!="subject"):
                    raise ValueError("Local-only reviewed endpoints required")
            expected_urls={c["source"]["url"] for rid in (left,right) for c in citations(records[rid])}
            if set(rationale_sources(link["rationale_source_urls"]))!=expected_urls:
                raise ValueError("Pending proposal must bind the exact endpoint source URLs")
            investigation=pending_investigation(link["investigation"]) if "investigation" in link else None
            assessment=pending_evidence_assessment(link["evidence_assessment"],{left,right},records) if "evidence_assessment" in link else None
            update=pending_evidence_update(link["evidence_update"],{left,right},records,assessment) if "evidence_update" in link else None
            numeric=pending_numeric_observations(link["numeric_observations"],{left,right},records,assessment,update) if "numeric_observations" in link else None
            reviewer=""
        else:
            if link.get("approved") is not True or "numeric_observations" in link:
                raise ValueError("Explicit semantic review required")
            reviewer=clean(link["reviewer"])
        rationale=clean(link["rationale"])
        evidence=[]
        seen=set()
        if not isinstance(link["evidence"],list):
            raise ValueError("Evidence list required")
        for ref in link["evidence"]:
            rid=ref["record_id"]
            if rid not in (left,right) or rid in seen:
                raise ValueError("Evidence must identify each endpoint exactly once")
            seen.add(rid)
            row=records[rid]
            text=row["text"]
            start,end=ref["start"],ref["end"]
            if ref["text_sha256"]!=sha(text.encode("utf-8")):
                raise ValueError("Stale evidence text hash")
            if (type(start) is not int or type(end) is not int
                    or not 0<=start<end<=len(text) or text[start:end]!=ref["quote"]
                    or not ref["quote"].strip()):
                raise ValueError("Evidence quote must match exact source span")
            if pending_local and (start!=0 or end!=len(text)):
                raise ValueError("Pending local proposal must preserve each complete scoped paragraph")
            evidence.append({"record_id":rid,"start":start,"end":end,"quote":ref["quote"],
                             "text_sha256":ref["text_sha256"],"citations":citations(row)})
        if seen!={left,right}:
            raise ValueError("Evidence required from both endpoints")
        result.append({"id":ident,"from":left,"to":right,"relation":relation,
                       "reviewer":reviewer,"rationale":rationale,
                       **({"approved":False,"local_retrieval_only":True} if pending_local else {}),
                       **({"investigation":investigation} if pending_local and investigation is not None else {}),
                       **({"evidence_assessment":assessment} if pending_local and assessment is not None else {}),
                       **({"numeric_observations":numeric} if pending_local and numeric is not None else {}),
                       **({"evidence_update":update} if pending_local and update is not None else {}),
                       **({"rationale_source_urls":rationale_sources(link["rationale_source_urls"])}
                          if "rationale_source_urls" in link else {}),
                       "evidence":sorted(evidence,key=lambda v:v["record_id"])})
    return sorted(result,key=lambda v:v["id"])


def fagverk_contrast_proposals(packet, corpus_id, records):
    """Bind explicitly proposed contrasts to exact reviewed retrieval records.

    Only the existing source review/freeze path can supply records. No source
    admission, new relation inference, or semantic/rights approval is done
    here. An absent or changed endpoint stays unresolved, including holdouts.
    The pending bundle deliberately cannot pass validate_links.
    """
    if (packet.get("status") != "review_proposals_only"
            or packet.get("approved") is not False
            or not isinstance(packet.get("pairs"), list)
            or not re.fullmatch(r"[0-9a-f]{40}", packet.get("source_revision", ""))
            or not re.fullmatch(r"[0-9a-f]{64}", corpus_id)):
        raise ValueError("Expected explicitly pending, pinned Fagverk proposals")
    from source_review import source_identity
    revision = packet["source_revision"]
    outcomes, links, seen = [], [], set()
    for proposal in packet["pairs"]:
        titles, endpoints = proposal["titles"], proposal["endpoints"]
        if (proposal.get("approved") is not False or not isinstance(titles, list)
                or len(titles) != 2 or not isinstance(endpoints, list)
                or len(endpoints) != 2):
            raise ValueError("Expected two explicitly unapproved endpoints")
        if proposal["classification"] not in (
                "contrast_candidate", "hold_definition_revision",
                "related_to_candidate", "related_to_hold"):
            raise ValueError("Unknown proposal classification")
        refs = []
        for title, endpoint in zip(titles, endpoints):
            path, key = endpoint["path"], endpoint["record_key"]
            source_identity("fagverk", "Paradispartiet/History-Go", revision, path)
            if (endpoint["source_revision"] != revision
                    or not re.fullmatch(r"concept:[^\s]+", key)
                    or not re.fullmatch(r"[0-9a-f]{64}", endpoint["sha256"])
                    or clean(title) != title):
                raise ValueError("Invalid pinned Fagverk concept")
            refs.append((path,key,endpoint["sha256"],title))
        identity = tuple(sorted((path,key) for path,key,_,_ in refs))
        if identity[0] == identity[1] or identity in seen:
            raise ValueError("Repeated or reflexive proposal")
        seen.add(identity)
        info = {"titles": titles, "classification": proposal["classification"],
                "endpoints": endpoints}
        if proposal["classification"] != "contrast_candidate":
            # Even a related_to_candidate might have an unresolved definition.
            # Never silently treat it as a contrast or ready for approval.
            outcomes.append({**info, "status": "held_not_contrast"})
            continue
        rationale = clean(proposal["rationale_proposal"])
        urls = rationale_sources(proposal["source_urls"])
        bound, reasons = [], []
        for path,key,digest,title in refs:
            url = ("https://github.com/Paradispartiet/History-Go/blob/"
                   + revision + "/" + quote(path,safe="/"))
            # Exact citation including origin survives the existing duplicate
            # consolidation. Never map a title or approximate text to a record.
            matches = []
            for rid,row in records.items():
                if (row["kind"] != "subject" or row.get("split") != "train"
                        or row["title"] != title or sha(row["text"].encode()) != digest):
                    continue
                for ref in citations(row):
                    source, origin = ref["source"], ref.get("origin",{})
                    if (source["url"] == url and source["revision"] == revision
                            and origin.get("record_key") == key
                            and origin.get("trace_type") == "concept_definition"
                            and origin.get("claim_ids") == []
                            and clean(source.get("rights",""))
                            and clean(source.get("reviewer",""))):
                        matches.append(rid)
                        break
            if len(matches) != 1:
                reasons.append({"record_key":key,"status":(
                    "not_in_exact_reviewed_retrieval" if not matches else "ambiguous")})
                continue
            bound.append(matches[0])
        if reasons or len(set(bound)) != 2:
            outcomes.append({**info,"status":"unresolved",
                             "reasons":reasons or [{"status":"same_retrieval_record"}]})
            continue
        left,right = sorted(bound)
        link_id = "fagverk-contrast:" + sha(json.dumps(
            [revision,identity],ensure_ascii=False,separators=(",",":")).encode())
        evidence = [{"record_id":rid,"start":0,"end":len(records[rid]["text"]),
                     "quote":records[rid]["text"],
                     "text_sha256":sha(records[rid]["text"].encode())}
                    for rid in (left,right)]
        links.append({"id":link_id,"from":left,"to":right,"relation":"contrasts_with",
                      "approved":False,"reviewer":"","rationale":rationale,
                      "rationale_source_urls":urls,"evidence":evidence})
        outcomes.append({**info,"status":"bound_pending_semantic_review","link_id":link_id,
                         "source_urls":urls,"review_note":clean(proposal["review_note"])})
    return {"format":"aha-fagverk-contrast-preflight-v1","corpus_id":corpus_id,
            "outcomes":outcomes,"approved":0,"canonical_write":False,
            "pending_bundle":{"format":"aha-semantic-links-v1","corpus_id":corpus_id,
                              "links":sorted(links,key=lambda v:v["id"])}}


def prepare_fagverk(root,corpus_id,packet):
    rows,mode=load_rows(root,corpus_id,allow_demo=False)
    if mode!="reviewed":
        raise ValueError("Reviewed retrieval corpus required")
    _,records=build_graph(rows)
    return fagverk_contrast_proposals(packet,corpus_id,records)


def neighbors(links,records,record_id,limit=20):
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Limit must be 1..100")
    if record_id not in records:
        return {"status":"not_in_retrieval","connections":[]}
    result=[]
    for edge in links:
        if record_id==edge["from"]:
            target=edge["to"]
            direction="outgoing"
        elif record_id==edge["to"]:
            target=edge["from"]
            direction="incoming"
        else:
            continue
        row=records[target]
        result.append({"target_id":target,"title":row["title"],"kind":row["kind"],
                       "direction":"symmetric" if edge["relation"] in SYMMETRIC else direction,
                       "link":edge})
    return {"status":"reviewed_connections" if result else "no_reviewed_connections",
            "connections":result[:limit],
            "warning":"Human-reviewed links are not independently proven facts. No multi-hop inference."}


def run(root,corpus_id,bundle,record=None,allow_demo=False):
    rows,mode=load_rows(root,corpus_id,allow_demo)
    graph,records=build_graph(rows)
    links=validate_links(bundle,corpus_id,records)
    return {"format":"aha-semantic-graph-v1","corpus_id":corpus_id,"mode":mode,
            **(neighbors(links,records,record) if record is not None else
               {"metadata_graph":graph,"semantic_links":links})}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("corpus_id")
    p.add_argument("bundle",type=Path)
    p.add_argument("--record")
    p.add_argument("--prepare-fagverk", action="store_true",
                   help="Bind pending Fagverk proposals to a reviewed retrieval corpus; never approve")
    p.add_argument("--allow-demo",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    bundle=json.loads(a.bundle.read_text(encoding="utf-8"))
    if a.prepare_fagverk:
        if a.allow_demo or a.record is not None or not a.out:
            p.error("Preparation requires a reviewed corpus and new private output path")
        result=prepare_fagverk(a.corpus,a.corpus_id,bundle)
    else:
        result=run(a.corpus,a.corpus_id,bundle,a.record,a.allow_demo)
    if a.out:
        # Preflight includes exact private source spans. Never print them.
        if a.prepare_fagverk:
            f=os.fdopen(os.open(a.out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8")
        else:
            f=a.out.open("x",encoding="utf-8")
        with f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write("\n")
    else:
        print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()


def resolve_pending_pair(records, links, left, right, *, anchor_id=None):
    """Resolve explicit title fragments over the entire audited source index.

    Return only one existing proposed relation. This is selection, not
    inference: no synonyms, free-text keywords, or hidden title registry.
    Exact matches win; otherwise a contiguous title fragment must identify
    precisely one subject in the complete index. A frozen anchor can supply
    the first source ID but never bypasses live pair replay in dialogue.
    """
    import re
    import unicodedata

    def normalize(text):
        return tuple(re.findall(r"[a-zæøå0-9]+", unicodedata.normalize("NFC", text).casefold()))

    def match(term):
        if not isinstance(term, str) or not 1 <= len(term) <= 120:
            return None
        phrase = normalize(term)
        if not phrase or (len(phrase) == 1 and len(phrase[0]) < 4):
            return None
        exact = [rid for rid, row in records.items()
                 if row["kind"] == "subject" and row["title"].casefold() == term.casefold()]
        if exact:
            return exact[0] if len(exact) == 1 else None
        # Punctuation is accepted only in an exact registered title, not
        # silently discarded from a potentially scope-changing fragment.
        if re.search(r"[^\w\s–—-]", term):
            return None
        hits = []
        for rid, row in records.items():
            if row["kind"] != "subject":
                continue
            title = normalize(row["title"])
            if any(title[i:i+len(phrase)] == phrase for i in range(len(title)-len(phrase)+1)):
                hits.append(rid)
        return hits[0] if len(hits) == 1 else None

    if anchor_id is not None:
        if left is not None or anchor_id not in records or records[anchor_id]["kind"] != "subject":
            return None
        a = anchor_id
    else:
        a = match(left)
    b = match(right)
    if a is None or b is None or a == b:
        return None
    matches = [link for link in links if {link["from"], link["to"]} == {a, b}]
    if len(matches) != 1:
        return None
    titles = [records[rid]["title"] for rid in (a, b)]
    if any(not 1 <= len(t) <= 120 or re.search(r"[«»<>?\n]", t) for t in titles):
        return None
    return {"record_ids": [a, b], "titles": titles, "link_id": matches[0]["id"],
            "exact_question": "Sammenlign «" + titles[0] + "» og «" + titles[1] + "»"}
