"""Read a History-Go checkout. Only inventory metadata leaves this tool."""
import argparse,hashlib,json,unicodedata
from pathlib import Path


def inventory(root,sample=True):
    root=Path(root).resolve()
    def read(path):
        f=(root/path).resolve()
        if not f.is_relative_to(root/"data/fagverk") or f.suffix!=".json":
            raise ValueError(path)
        return json.loads(f.read_text(encoding="utf8"))
    subjects=read("data/fagverk/fagverk_registry.json")["subjects"]
    report=dict(source="Paradispartiet/History-Go",sample=sample,subjects={},
                chapters=0,paragraphs=0,words=0,linked=0,duplicates=0)
    seen=set()
    for name,subject in subjects.items():
        chapters=subject["chapters"]
        report["chapters"]+=len(chapters)
        result=dict(count=len(chapters),files=[])
        report["subjects"][name]=result
        for entry in chapters[:1] if sample else chapters:
            path=entry["file"]
            chapter=read(path)
            paths=chapter.get("moduleFiles") or [path]
            for p in paths[:1] if sample else paths:
                doc=read(p)
                item=dict(chapter=path,file=p,words=0,paragraphs=0,linked=0,
                          sha256=hashlib.sha256((root/p).read_bytes().rstrip()).hexdigest(),
                          rights="review",training=False)
                result["files"].append(item)
                for s in doc["sections"]:
                    links=s.get("paragraphClaimIds",[])
                    for i,t in enumerate(s["paragraphs"]):
                        norm=" ".join(unicodedata.normalize("NFC",t).split())
                        if not norm:
                            raise ValueError(p)
                        if norm in seen:
                            report["duplicates"]+=1
                            continue
                        seen.add(norm)
                        item["words"]+=len(norm.split())
                        item["paragraphs"]+=1
                        item["linked"]+=int(i<len(links) and bool(links[i]))
                for key in ("words","paragraphs","linked"):
                    report[key]+=item[key]
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("checkout")
    parser.add_argument("--all",action="store_true")
    args=parser.parse_args()
    print(json.dumps(inventory(args.checkout,not args.all),ensure_ascii=False,indent=2))
