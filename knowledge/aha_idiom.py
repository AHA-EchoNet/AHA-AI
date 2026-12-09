"""Import only reviewed, source-supported expression meanings, never editorial hypotheses."""
import hashlib
import json
import re
from urllib.parse import urlparse

from knowledge import clean, normalize

PATH="knowledge/klisjebibliotek/nb.json"
REVIEWED={"kildekontrollert","faglig gjennomgått"}


def meaning_sources(entry):
    urls=set()
    for source in entry["sources"]:
        support=source.get("supports")
        if (source.get("verification")!="verified" or not isinstance(support,str)
                or "meaning" not in {v.strip() for v in support.split(",")}):
            continue
        url=clean(source["url"])
        parsed=urlparse(url)
        if parsed.scheme=="https" and parsed.hostname and not parsed.username and not parsed.password:
            urls.add(url)
    return sorted(urls)


def candidates(doc):
    if doc["schema_version"]!=1 or doc["language"]!="nb" or not isinstance(doc["entries"],list):
        raise ValueError("Unsupported expression register")
    entries={}
    for entry in doc["entries"]:
        key=entry["id"]
        if not re.fullmatch(r"kl-\d{5}",key) or key in entries:
            raise ValueError("Invalid or duplicate expression ID")
        clean(entry["expression"])
        clean(entry["meaning"])
        entries[key]=entry
    return entries


def export(raw,review):
    if (hashlib.sha256(raw).hexdigest()!=review["sha256"]
            or review["path"]!=PATH or not re.fullmatch(r"[0-9a-f]{40}",review["revision"])):
        raise ValueError("Expected exact pinned expression register")
    entries=candidates(json.loads(raw))
    selected=review["entries"]
    if not isinstance(selected,dict) or not selected:
        raise ValueError("Explicit reviewed expressions required")
    result=[]
    for key,decision in sorted(selected.items()):
        if key not in entries:
            raise ValueError("Unknown expression ID")
        entry=entries[key]
        if entry["status"] not in REVIEWED:
            raise ValueError("Expression still requires editorial review: "+key)
        urls=meaning_sources(entry)
        if not urls:
            raise ValueError("No verified meaning evidence: "+key)
        if any(decision.get(flag) is not True for flag in
               ("training_approved","redistribution_approved","public_content","meaning_reviewed")):
            raise ValueError("Meaning, rights or privacy review incomplete")
        facts=decision["canonical_fact_ids"]
        if not isinstance(facts,list) or not facts:
            raise ValueError("Reviewed canonical fact IDs required")
        expression=clean(entry["expression"])
        row={"id":"aha:idiom:"+key,"kind":"language","language":"nb","title":expression,
             "group_id":clean(decision["group_id"]),"canonical_fact_ids":facts,
             "approved":True,"public_content":True,
             "source":{"url":"https://github.com/EchoNetAHA/AHA-EchoNet/blob/"+review["revision"]+"/"+PATH,
                       "revision":review["revision"],"rights":clean(decision["rights"]),
                       "reviewer":clean(decision["reviewer"])},
             "content":{"format":"definition","term":expression,"definition":clean(entry["meaning"])},
             "origin":{"entry_id":key,"verified_source_urls":urls}}
        normalize(row)
        result.append(row)
    return result
