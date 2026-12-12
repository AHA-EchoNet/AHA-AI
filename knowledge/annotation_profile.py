"""Local annotation-only profile for explicitly normalized CoNLL-U.

Not a raw NDT reader: verify and normalize NDT's actual format locally first.
Never export forms, lemmas, sentences, identifiers, or token sequences.
No weights, network calls, automatic rights approvals, or corpus export.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from library_readiness import private_destination
from literature_intake import write_private

SPLITS=("train","dev","test")
LANGS=("nb","nn")
UPOS=set("ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X".split())
RELS=set("acl advcl advmod amod appos aux case cc ccomp clf compound conj cop csubj dep det discourse dislocated expl fixed flat goeswith iobj list mark nmod nsubj nummod obj obl orphan parataxis punct reparandum root vocative xcomp".split())
MAX_BYTES=32_000_000
MAX_ROWS=1_000_000

def sha(raw):return hashlib.sha256(raw).hexdigest()

def profile(raw):
    if not 0<len(raw)<=MAX_BYTES:raise ValueError("Input byte limit")
    text=raw.decode("utf-8-sig")
    pos=Counter();rels=Counter();lengths=Counter();docs=set();sentences=set()
    doc=None;sid=None;tokens={};count=0
    def flush():
        nonlocal sid,tokens
        if not tokens:
            if sid is not None:raise ValueError("Sentence ID without tokens")
            return
        if doc is None or sid is None:raise ValueError("Document and sentence IDs required")
        if (doc,sid) in sentences:raise ValueError("Duplicate sentence ID")
        sentences.add((doc,sid));docs.add(doc)
        if set(tokens)!=set(range(1,len(tokens)+1)):raise ValueError("Noncontiguous word IDs")
        if sum(h==0 for _,h,_ in tokens.values())!=1:raise ValueError("Expected one root")
        for i,(p,h,r) in tokens.items():
            if h==i or (h!=0 and h not in tokens) or (h==0)!=(r=="root"):
                raise ValueError("Invalid dependency")
            visited={i};cursor=h
            while cursor:
                if cursor in visited:raise ValueError("Dependency cycle")
                visited.add(cursor);cursor=tokens[cursor][1]
            pos[p]+=1;rels[r]+=1
        n=len(tokens)
        bucket="1-10" if n<=10 else "11-20" if n<=20 else "21-40" if n<=40 else "41+"
        lengths[bucket]+=1
        tokens={};sid=None
    for line in text.splitlines():
        if not line.strip():flush();continue
        if line.startswith("#"):
            if line.startswith("# newdoc id = "):
                if tokens or sid is not None:raise ValueError("Document boundary inside sentence")
                doc=line[len("# newdoc id = "):].strip()
                if not doc:raise ValueError("Empty document ID")
            elif line.startswith("# sent_id = "):
                if tokens or sid is not None:raise ValueError("Repeated sentence ID")
                sid=line[len("# sent_id = "):].strip()
                if not sid:raise ValueError("Empty sentence ID")
            continue
        parts=line.split("\t")
        if len(parts)!=10:raise ValueError("Expected normalized CoNLL-U")
        if re.fullmatch(r"[1-9][0-9]*[-.][1-9][0-9]*",parts[0]):continue
        if not re.fullmatch(r"[1-9][0-9]*",parts[0]) or not re.fullmatch(r"0|[1-9][0-9]*",parts[6]):
            raise ValueError("Invalid word or head ID")
        i,h=int(parts[0]),int(parts[6]);p=parts[3];r=parts[7].split(":",1)[0]
        if i in tokens or p not in UPOS or r not in RELS:raise ValueError("Invalid annotation label")
        tokens[i]=(p,h,r);count+=1
        if count>MAX_ROWS or len(tokens)>1000:raise ValueError("Annotation row limit")
    flush()
    if not count:raise ValueError("Empty annotation file")
    return {"documents":len(docs),"sentences":len(sentences),"tokens":count,
            "upos":dict(sorted(pos.items())),"relations":dict(sorted(rels.items())),
            "sentence_length_bands":dict(sorted(lengths.items()))},docs

def summarize(manifest,root):
    if (set(manifest)!={"format","dataset","version","license_scope","normalization_reviewed","files"} or
        manifest["format"]!="aha-normalized-annotation-profile-v1" or manifest["dataset"]!="ndt-2" or
        manifest["version"]!="2.0" or manifest["license_scope"]!="annotation_only" or
        manifest["normalization_reviewed"] is not True):
        raise ValueError("Explicitly reviewed annotation-only normalization required")
    root=Path(root).resolve();seen=set();hashes=set();owners={};out={}
    if len(manifest["files"])!=6:raise ValueError("Exactly six language/split files required")
    for f in manifest["files"]:
        if set(f)!={"language","split","file","sha256"} or f["language"] not in LANGS or f["split"] not in SPLITS:
            raise ValueError("Unexpected file metadata")
        key=(f["language"],f["split"])
        if key in seen or f["sha256"] in hashes:raise ValueError("Duplicate split or file")
        seen.add(key);hashes.add(f["sha256"])
        name=f["file"]
        if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_-]+\.conllu",name):raise ValueError("Invalid local filename")
        p=root/name
        if p.is_symlink() or not p.is_file():raise ValueError("Regular local file required")
        with p.open("rb") as h:raw=h.read(MAX_BYTES+1)
        if sha(raw)!=f["sha256"]:raise ValueError("File checksum mismatch")
        stats,docs=profile(raw)
        for doc in docs:
            # Require canonical document IDs stable across both language versions.
            if owners.setdefault(doc,f["split"])!=f["split"]:raise ValueError("Document crosses official splits")
        out["/".join(key)]={**stats,"sha256":f["sha256"]}
    if seen!={(l,s) for l in LANGS for s in SPLITS}:raise ValueError("Missing language/split")
    return {"format":"aha-annotation-profile-v1","dataset":"ndt-2","version":"2.0",
            "mode":"local_aggregate_only","files":out,"original_text_exported":False,
            "training_records_created":0,"training_started":False,"rights_verified_by_software":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("root",type=Path);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();r=summarize(json.loads(a.manifest.read_text(encoding="utf-8")),a.root)
    write_private(a.out,json.dumps(r,indent=2)+"\n")
    print(json.dumps({"files":len(r["files"]),"tokens":sum(v["tokens"] for v in r["files"].values()),
                      "training_records_created":0,"original_text_exported":False}))
