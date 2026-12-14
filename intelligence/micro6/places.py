"""Read only named prose fields. Never export prose, coordinates or personal records."""
import hashlib,json,re,sys,unicodedata
from pathlib import Path
from collections import Counter
from inventory import inventory


def normalize(t):
    return " ".join(unicodedata.normalize("NFC",t).split())


def pieces(t):
    if t is None:
        return
    if isinstance(t,list):
        for v in t:
            yield from pieces(v)
    elif isinstance(t,str):
        for p in re.split(r"\n\s*\n",t):
            if normalize(p):
                yield normalize(p)
    else:
        raise TypeError(type(t))


def words(t):
    return re.findall(r"\w+",t.casefold())


def windows(t,n=12):
    tokens=words(t)
    for i in range(len(tokens)-n+1):
        yield hashlib.blake2b(" ".join(tokens[i:i+n]).encode(),digest_size=16).digest()


def fields(doc):
    f=doc.get("fagverk") or {}
    return {"article":f.get("article"),"intro":f.get("intro"),"desc":doc.get("desc"),
            "history":[v.get("summary") for v in doc.get("history_layers") or [] if isinstance(v,dict)],
            "popupDesc":doc.get("popupDesc")}


def main(root,revision):
    root=Path(root).resolve()
    def read(p):
        f=(root/p).resolve()
        if not f.is_relative_to(root/"data") or f.suffix!=".json":
            raise ValueError(p)
        return json.loads(f.read_text(encoding="utf8"))
    registry=inventory(root,False)
    base={normalize(p) for s in registry["subjects"].values() for f in s["files"]
          for section in read(f["file"])["sections"] for p in section["paragraphs"]}
    assert len(base)==registry["paragraphs"]
    ref={w for t in base for w in windows(t)}
    paths=read("data/places/manifest.json")["files"]
    assert len(paths)==len(set(paths))
    docs=[read("data/"+p) for p in paths]
    ids=[d["id"] for d in docs]
    data=[fields(d) for d in docs]
    report={"revision":revision,"training":False,"files":len(paths),"ids":len(set(ids)),
            "subjects":registry["words"],"fields":{}}
    seen=set()
    spans=set()
    for key in data[0]:
        c=Counter()
        for d in data:
            blocks=list(pieces(d[key]))
            c["files"]+=bool(blocks)
            for t in blocks:
                c["raw"]+=len(t.split())
                c["blocks"]+=1
                if t in base:
                    c["exact_subject"]+=1
                    continue
                if t in seen:
                    c["repeated"]+=1
                    continue
                seen.add(t)
                c["added_words"]+=len(t.split())
                seq=set(windows(t))
                c["shares_subject_span"]+=not seq.isdisjoint(ref)
                c["shares_previous_span"]+=not seq.isdisjoint(spans)
                c["all_spans_seen"]+=bool(seq) and seq.issubset(spans)
                spans.update(seq)
        report["fields"][key]=dict(c)
    report["unique_blocks"]=len(seen)
    report["added_words"]=sum(len(t.split()) for t in seen)
    assert report["added_words"]==sum(c.get("added_words",0) for c in report["fields"].values())
    report["combined"]=report["added_words"]+registry["words"]
    report["digest"]=hashlib.sha256(json.dumps(sorted(seen),ensure_ascii=False).encode()).hexdigest()
    report["article_with_source_url"]=sum(bool(list(pieces(d["article"]))) and any(
        isinstance(u,str) and u.startswith(("https://","http://")) for u in (doc.get("fagverk") or {}).get("source_urls") or [])
        for doc,d in zip(docs,data))
    return report


if __name__=="__main__":
    print(json.dumps(main(*sys.argv[1:]),indent=2))
