"""Bounded local TEI literature intake. No download, training or auto-approval.

The catalogue licence is not a work-level rights determination. Only reviewed
passages can be exported using the existing AHA record format.
"""
import argparse
import hashlib
import io
import json
import os
import re
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from collections import Counter
from urllib.parse import urlparse
from knowledge import clean, normalize, fingerprint, split_for
from library_readiness import private_destination

CATALOGUE="https://www.nb.no/sprakbanken/ressurskatalog/oai-nb-no-sbr-81/"
ARCHIVE_URL="https://www.nb.no/sbfil/tekst/20230119_bokselskap.no.tar.gz"
VERSION="2023-01-19"
TEI="{http://www.tei-c.org/ns/1.0}"
MAX_ARCHIVE=64_000_000
MAX_MEMBER=16_000_000
MAX_TOTAL=512_000_000
MAX_MEMBERS=5000
MAX_PASSAGES=200000
MAX_ARCHIVE_PASSAGES=500000
MAX_TEXT=12000
FLAGS=("training_approved","redistribution_approved","public_content")
EXCLUDE={"note","fw","figure","figDesc","pb","lb","cb","gap"}
AMBIGUOUS={"choice","app","subst","del","add","supplied","unclear","foreign"}
BLOCKS={"p","l","head","div","lg","sp","list","table"}
def digest(data):return hashlib.sha256(data).hexdigest()
def text_digest(s):return digest(s.encode("utf-8"))

def archive_bytes(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_ARCHIVE+1)
    if not 1<=len(raw)<=MAX_ARCHIVE:raise ValueError("Archive size limit")
    return raw

def safe_path(name):
    if not isinstance(name,str) or "\\" in name or any(ord(c)<32 for c in name):
        raise ValueError("Unsafe archive path")
    p=PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts or ":" in name:
        raise ValueError("Unsafe archive path")
    return str(p)

def xml_members(raw):
    seen=set();total=0;count=0
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as archive:
        for item in archive:
            count+=1
            if count>MAX_MEMBERS:raise ValueError("Archive member count limit")
            if item.isdir():
                if item.name not in (".","./"):safe_path(item.name)
                continue
            path=safe_path(item.name)
            if not item.isfile() or path in seen:
                raise ValueError("Unexpected archive member or duplicate path")
            seen.add(path)
            if not 0<=item.size<=MAX_MEMBER:raise ValueError("Member size limit")
            total+=item.size
            if total>MAX_TOTAL:raise ValueError("Expanded byte limit")
            if not path.lower().endswith(".xml"):continue
            with archive.extractfile(item) as f:data=f.read(MAX_MEMBER+1)
            if len(data)!=item.size:raise ValueError("Member byte mismatch")
            yield path,data

def local_name(tag):
    if not isinstance(tag,str) or not tag.startswith(TEI):raise ValueError("Non-TEI element")
    return tag[len(TEI):]

def visible_text(node):
    parts=[node.text or ""]
    for child in node:
        name=local_name(child.tag)
        if name in AMBIGUOUS or name in BLOCKS:
            raise ValueError("Ambiguous editorial or nested block")
        if name not in EXCLUDE:parts.append(visible_text(child))
        elif name in {"lb","cb","pb"}:parts.append(" ")
        parts.append(child.tail or "")
    return "".join(parts)

# Permit removal of one simple external TEI DTD declaration, without ever
# fetching it or processing its contents. No internal subset or entities.
# All diagnostic labels are fixed, never derived from document text.
EXTERNAL_DTD=re.compile(
    r'''<!DOCTYPE[ \t\r\n]+TEI[ \t\r\n]+(?:SYSTEM[ \t\r\n]+(?:"[^"<>\[\]]+"|'[^'<>\[\]]+')|PUBLIC[ \t\r\n]+(?:"[^"<>\[\]]+"|'[^'<>\[\]]+')[ \t\r\n]+(?:"[^"<>\[\]]+"|'[^'<>\[\]]+'))[ \t\r\n]*>''')
PROLOGUE=re.compile(r"(?:\s|<\?[^?]*(?:\?(?!>)[^?]*)*\?>|<!--(?:(?!-->).)*-->)*",re.S)
DECLARATION=re.compile(r"<!\s*(?:DOCTYPE|ENTITY)\b",re.I)

class LiteratureSchemaError(ValueError):
    def __init__(self,code):
        super().__init__(code)
        self.code=code

def grouped_bodies(group, ns):
    """Collect leaf bodies in reading order, excluding front and back matter."""
    bodies = []
    pending = [group]
    while pending:
        node = pending.pop()
        if node.tag == ns + "body":
            bodies.append(node)
            continue
        children = [child for child in node
                    if child.tag not in {ns + "front", ns + "back", ns + "head"}]
        if node.tag == ns + "group":
            valid = children and all(c.tag in {ns + "text", ns + "group"} for c in children)
        else:
            valid = len(children) == 1 and children[0].tag in {ns + "body", ns + "group"}
        if not valid:
            raise LiteratureSchemaError("unsupported_group_layout")
        pending.extend(reversed(children))
    return bodies


def parse_document(raw):
    try:
        decoded=raw.decode("utf-8-sig")
    except UnicodeError:
        raise LiteratureSchemaError("unsupported_encoding") from None
    # An actual NUL is never valid in UTF-8 XML and must not pass the scanner.
    if "\x00" in decoded:
        raise LiteratureSchemaError("unsupported_encoding")
    declarations=list(DECLARATION.finditer(decoded))
    removed=False
    if declarations:
        m=EXTERNAL_DTD.match(decoded,declarations[0].start())
        if len(declarations)!=1 or m is None or not PROLOGUE.fullmatch(decoded[:m.start()]):
            raise LiteratureSchemaError("unsafe_or_unsupported_dtd")
        decoded=decoded[:m.start()]+decoded[m.end():]
        removed=True
    if DECLARATION.search(decoded):
        raise LiteratureSchemaError("unsafe_or_unsupported_dtd")
    try:
        root=ET.fromstring(decoded)
    except ET.ParseError:
        raise LiteratureSchemaError("xml_parse_error") from None
    if root.tag not in (TEI+"TEI","TEI"):
        code=("tei_p4_root" if root.tag=="TEI.2" else
              "tei_corpus_root" if root.tag in (TEI+"teiCorpus","teiCorpus") else "unsupported_xml_root")
        raise LiteratureSchemaError(code)
    ns=TEI if root.tag==TEI+"TEI" else ""
    bodies=root.findall("./"+ns+"text/"+ns+"body")
    groups = root.findall(f"./{ns}text/{ns}group")
    if groups:
        if bodies or len(groups) != 1 or len(root.findall(ns + "text")) != 1:
            raise LiteratureSchemaError("unsupported_group_layout")
        body = ET.Element(ns + "group")
        body.extend(grouped_bodies(groups[0], ns))
    elif len(bodies) == 1:
        body = bodies[0]
    else:
        raise LiteratureSchemaError("unsupported_body_layout")
    # Admit only a uniform body vocabulary. Never strip arbitrary namespaces.
    if ns=="":
        for element in body.iter():
            if not isinstance(element.tag,str) or "{" in element.tag or "}" in element.tag:
                raise LiteratureSchemaError("mixed_body_namespace")
        for element in body.iter():
            element.tag=TEI+element.tag
        layout="unnamespaced"
    else:
        if any(not isinstance(e.tag,str) or not e.tag.startswith(TEI) for e in body.iter()):
            raise LiteratureSchemaError("mixed_body_namespace")
        layout="namespaced"
    return body,removed,("grouped_" + layout if groups else layout)


def passages(raw, include_segments=False):
    body,_,_=parse_document(raw)
    result=[];excluded=0;ordinal=0;segment=0
    def walk(node):
        nonlocal ordinal,excluded,segment
        name=local_name(node.tag)
        if name in EXCLUDE or name in AMBIGUOUS:
            segment+=1
            return
        if name in ("p","l"):
            ordinal+=1
            if ordinal>MAX_PASSAGES:raise ValueError("Passage count limit")
            try:s=clean(visible_text(node))
            except ValueError:
                excluded+=1;segment+=1;return
            if not 20<=len(s)<=MAX_TEXT:
                excluded+=1;segment+=1;return
            row={"index":ordinal,"text":s,"sha256":text_digest(s),"characters":len(s),"word_count":len(re.findall(r"\w+",s,flags=re.UNICODE))}
            if include_segments:row.update(segment=segment,kind=name)
            result.append(row)
            return
        # Never join across divisions, speakers, verse groups, omitted blocks
        # or unknown markup. Preserve exactly the prior passage admission.
        segment+=1
        if name in {"body","div","lg","sp","quote","ab","floatingText","text","group"}:
            for child in node:walk(child)
        segment+=1
    if body.tag == TEI + "group":
        for work_index, child in enumerate(body, 1):
            start = len(result)
            walk(child)
            for row in result[start:]:
                row["work_index"] = work_index
    else:
        walk(body)
    return result,excluded

def review_queue(raw):
    works=[];blocked=[];total_passages=0;seen=set()
    for path,data in xml_members(raw):
        sha=digest(data)
        if sha in seen:
            blocked.append({"path":path,"sha256":sha,"reason":"duplicate_xml"})
            continue
        seen.add(sha)
        try:rows,excluded=passages(data)
        except LiteratureSchemaError as exc:
            blocked.append({"path":path,"sha256":sha,"reason":exc.code})
            continue
        except (ValueError,ET.ParseError,UnicodeError,RecursionError) as exc:
            blocked.append({"path":path,"sha256":sha,"reason":type(exc).__name__})
            continue
        if not rows:
            blocked.append({"path":path,"sha256":sha,"reason":"no_eligible_passages"})
            continue
        total_passages+=len(rows)
        if total_passages>MAX_ARCHIVE_PASSAGES:raise ValueError("Total passage count limit")
        works.append({"path":path,"xml_sha256":sha,"excluded_passages":excluded,
                      "title":"","author_id":"","work_id":"","language":"","rights":"",
                      "reviewer":"","source_url":"","group_id":"","selected_indices":[],
                      **{k:False for k in FLAGS},
                      "passages":[{k:v for k,v in p.items() if k!="text"} for p in rows]})
    if not works and not blocked:raise ValueError("No XML documents")
    return {"format":"aha-literature-review-v2","dataset":"bokselskap-2023","catalogue":CATALOGUE,
            "archive_url":ARCHIVE_URL,"version":VERSION,"archive_sha256":digest(raw),
            "archive_bytes":len(raw),"works":works,"blocked":blocked,"candidate_passages":total_passages,
            "training_approved":0,"production_corpus_created":False}

def export_rows(raw,review):
    # Recompute metadata from exact bytes. Do not trust a hand-edited candidate list.
    baseline=review_queue(raw)
    for k in ("format","dataset","catalogue","archive_url","version","archive_sha256","archive_bytes","candidate_passages","blocked"):
        if review.get(k)!=baseline[k]:raise ValueError("Review archive or metadata mismatch")
    base={w["path"]:w for w in baseline["works"]}
    choices={};author_groups={};work_owners={};group_owners={}
    for w in review["works"]:
        if w["path"] in choices or w["path"] not in base:raise ValueError("Duplicate or unknown reviewed document")
        b=base[w["path"]]
        if set(w)!=set(b) or any(w[k]!=b[k] for k in ("xml_sha256","passages","excluded_passages")):
            raise ValueError("Stale or altered passage inventory")
        flags=[w[k] for k in FLAGS]
        if all(v is False for v in flags):
            if w["selected_indices"]:raise ValueError("Selection without approval")
            choices[w["path"]]=None;continue
        if any("work_index" in row for row in b["passages"]):
            raise ValueError("Grouped texts require individual rights review before export")
        if any(v is not True for v in flags):raise ValueError("Partial rights approval")
        title,author,work,language,rights,reviewer,url,group=(clean(w[k]) for k in
            ("title","author_id","work_id","language","rights","reviewer","source_url","group_id"))
        parsed=urlparse(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Reviewed source URL required")
        if language not in ("nb","nn","no"):raise ValueError("Reviewed language required")
        if not re.fullmatch(r"[a-z0-9][a-z0-9:_-]{1,127}",author) or not re.fullmatch(r"[a-z0-9][a-z0-9:_-]{1,127}",work):
            raise ValueError("Canonical author/work identifiers required")
        group=group.casefold()
        if author_groups.setdefault(author,group)!=group or group_owners.setdefault(group,author)!=author:
            raise ValueError("Author grouping conflict")
        if work_owners.setdefault(work,w["path"])!=w["path"]:raise ValueError("Duplicate work identity")
        selected=w["selected_indices"]
        available={p["index"] for p in b["passages"]}
        if not isinstance(selected,list) or not selected or any(type(i) is not int or i not in available for i in selected) or len(set(selected))!=len(selected):
            raise ValueError("Explicit valid passage selection required")
        choices[w["path"]]=(title,author,work,language,rights,reviewer,url,group,set(selected))
    if set(choices)!=set(base):raise ValueError("Incomplete review inventory")
    out=[];seen={}
    for path,data in xml_members(raw):
        choice=choices.get(path)
        if choice is None:continue
        title,author,work,language,rights,reviewer,url,group,selected=choice
        rows,_=passages(data)
        for p in rows:
            if p["index"] not in selected:continue
            fp=fingerprint(p["text"])
            if fp in seen and seen[fp]!=group:raise ValueError("Duplicate text in different author groups")
            seen[fp]=group
            row={"id":"literature:"+work+":"+str(p["index"]),"kind":"writing","language":language,
                 "title":title,"group_id":group,"canonical_fact_ids":["literary-work:"+work],
                 "approved":True,"public_content":True,
                 "source":{"url":url,"revision":VERSION+":"+digest(data),"rights":rights,"reviewer":reviewer},
                 "origin":{"passage_id":work+":"+str(p["index"]),"passage_sha256":p["sha256"]},
                 "content":{"text":p["text"]}}
            normalize(row);out.append(row)
    if not out:raise ValueError("No explicitly approved literary passages")
    return out

def write_private(path,payload):
    p=private_destination(path)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as f:f.write(payload)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="cmd",required=True)
    for name in ("prepare","export"):
        s=subs.add_parser(name);s.add_argument("archive",type=Path);s.add_argument("--out",type=Path,required=True)
        if name=="export":s.add_argument("--review",type=Path,required=True)
    a=p.parse_args();raw=archive_bytes(a.archive)
    if a.cmd=="prepare":
        r=review_queue(raw)
        write_private(a.out,json.dumps(r,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps({"works":len(r["works"]),"blocked":len(r["blocked"]),"candidate_passages":r["candidate_passages"],"training_approved":0}))
    else:
        rows=export_rows(raw,json.loads(a.review.read_text(encoding="utf-8")))
        write_private(a.out,"".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows))
        print(json.dumps({"exported":len(rows),"splits":dict(Counter(split_for(r["group_id"]) for r in rows)),"training_started":False}))
