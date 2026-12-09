"""Reviewed semantic connections between frozen AHA retrieval records."""
import argparse
import json
from pathlib import Path

from knowledge import clean, citations
from knowledge_graph import load_rows, build_graph, sha

RELATIONS={"explains","example_of","prerequisite_for","contrasts_with","related_to"}
SYMMETRIC={"contrasts_with","related_to"}


def validate_links(bundle, corpus_id, records):
    if (bundle["format"]!="aha-semantic-links-v1" or bundle["corpus_id"]!=corpus_id
            or not isinstance(bundle["links"],list)):
        raise ValueError("Semantic bundle must match the pinned corpus")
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
        if link.get("approved") is not True:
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
            evidence.append({"record_id":rid,"start":start,"end":end,"quote":ref["quote"],
                             "text_sha256":ref["text_sha256"],"citations":citations(row)})
        if seen!={left,right}:
            raise ValueError("Evidence required from both endpoints")
        result.append({"id":ident,"from":left,"to":right,"relation":relation,
                       "reviewer":reviewer,"rationale":rationale,
                       "evidence":sorted(evidence,key=lambda v:v["record_id"])})
    return sorted(result,key=lambda v:v["id"])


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
    p.add_argument("--allow-demo",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    result=run(a.corpus,a.corpus_id,json.loads(a.bundle.read_text(encoding="utf-8")),
               a.record,a.allow_demo)
    if a.out:
        with a.out.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write("\n")
    else:
        print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
