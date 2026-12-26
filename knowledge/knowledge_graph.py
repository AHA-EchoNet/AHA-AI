"""AHA graph of reviewed record metadata, not inferred factual relationships."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from knowledge import citations, clean, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH

INDEX="retrieval/search.jsonl"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_rows(root, corpus_id, allow_demo=False):
    root=Path(root)
    raw=(root/"manifest.json").read_bytes()
    if sha(raw)!=corpus_id or (root/"manifest.sha256").read_text().strip()!=corpus_id:
        raise ValueError("Corpus manifest mismatch")
    manifest=json.loads(raw)
    mode=manifest["mode"]
    if manifest["format"]!="aha-corpus-v1" or (mode!="reviewed" and not (mode=="demo" and allow_demo)):
        raise ValueError("Reviewed corpus required; demo needs opt-in")
    raw=(root/INDEX).read_bytes()
    meta=manifest["files"][INDEX]
    if sha(raw)!=meta["sha256"] or len(raw)!=meta["bytes"]:
        raise ValueError("Retrieval checksum mismatch")
    return [json.loads(line) for line in raw.splitlines() if line.strip()],mode


def build_graph(rows, *, local_retrieval=False):
    nodes={}
    edges=set()
    records={}
    fact_groups={}
    def add(node_type,key,**fields):
        # Typed IDs avoid collisions between a record, group and fact.
        ident=f"{node_type}:{key}"
        value={"id":ident,"type":node_type,**fields}
        if ident in nodes and nodes[ident]!=value:
            raise ValueError("Conflicting graph node")
        nodes[ident]=value
        return ident
    for row in rows:
        if local_retrieval:
            auth=row.get("authorization")
            if (row.get("split")!=LOCAL_RETRIEVAL_SCOPE or row.get("use_scope")!=LOCAL_RETRIEVAL_SCOPE
                    or row.get("kind") not in ("subject","place") or not row.get("canonical_fact_ids")
                    or row.get("qa") is not None or not isinstance(auth,dict)
                    or set(auth)!=set(LOCAL_RETRIEVAL_AUTH)
                    or any(auth.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items())):
                raise ValueError("Non-local or unauthorized retrieval record")
        elif (row.get("split")!="train" or row.get("kind") not in ("language","writing","subject","place")
                or "use_scope" in row or "authorization" in row):
            raise ValueError("Non-retrieval record")
        key=clean(row["id"])
        if key in records:
            raise ValueError("Duplicate record")
        records[key]=row
        rid=add("record",key,title=row["title"],kind=row["kind"])
        group=clean(row["group_id"])
        gid=add("group",group,label=group)
        edges.add((rid,"member_of_review_group",gid))
        for fact in row.get("canonical_fact_ids",[]):
            fact=clean(fact)
            if fact_groups.setdefault(fact,group)!=group:
                raise ValueError("Fact crosses review groups")
            fid=add("fact",fact,label=fact)
            edges.add((rid,"assigned_canonical_fact",fid))
        for ref in citations(row):
            source=ref["source"]
            # One source node per exact URL and revision, never just hostname.
            locator=json.dumps([source["url"],source["revision"]],ensure_ascii=False)
            sid=add("source",sha(locator.encode()),url=source["url"],revision=source["revision"])
            edges.add((rid,"has_source",sid))
    graph={"nodes":[nodes[k] for k in sorted(nodes)],
           "edges":[{"from":a,"relation":b,"to":c} for a,b,c in sorted(edges)]}
    return graph,records


def related(graph, records, record_id, limit=10, *, same_source_only=False):
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Limit must be 1..100")
    if record_id not in records:
        return {"status":"not_in_retrieval","record_id":record_id,"related":[]}
    rid="record:"+record_id
    by_record=defaultdict(list)
    by_target=defaultdict(list)
    for edge in graph["edges"]:
        by_record[edge["from"]].append(edge)
        by_target[edge["to"]].append(edge)
    hits=defaultdict(set)
    for edge in by_record[rid]:
        # Sharing a source is provenance, not semantic relatedness.
        if (edge["relation"]=="has_source") != same_source_only:
            continue
        for other in by_target[edge["to"]]:
            if other["from"]!=rid and other["relation"]==edge["relation"]:
                hits[other["from"]].add((edge["relation"],edge["to"]))
    def rank(item):
        key,links=item
        return (-sum(t=="assigned_canonical_fact" for t,_ in links),-len(links),key)
    result=[]
    for ident,links in sorted(hits.items(),key=rank)[:limit]:
        row=records[ident.removeprefix("record:")]
        result.append({"record_id":row["id"],"title":row["title"],"kind":row["kind"],
                       "quote":row["text"],"evidence":citations(row),
                       "connections":[{"relation":t,"via":v} for t,v in sorted(links)]})
    return {"status":"related_records" if result else "no_related_records",
            "record_id":record_id,"related":result,
            "warning":("Shared exact source URL and revision is provenance only, not a semantic or causal relation."
                       if same_source_only else "Shared review metadata is not proof of a semantic or causal relation.")}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("corpus_id")
    p.add_argument("--allow-demo",action="store_true")
    p.add_argument("--record")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    rows,mode=load_rows(a.corpus,a.corpus_id,a.allow_demo)
    graph,records=build_graph(rows)
    result={"format":"aha-knowledge-graph-v1","mode":mode,"corpus_id":a.corpus_id,
            **(related(graph,records,a.record) if a.record else graph)}
    if a.out:
        with a.out.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
            f.write("\n")
    else:
        print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
