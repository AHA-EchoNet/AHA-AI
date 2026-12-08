"""Bounded, evidence-preserving traversal of explicitly reviewed semantic links.

This is a rule-based study-path engine, not a general-purpose logical prover.
"""
import argparse
import json
from collections import deque, defaultdict
from pathlib import Path

from knowledge_graph import load_rows, build_graph
from semantic_links import validate_links

MAX_VISITED=2000
MAX_DEPTH=8


def study_path(links, records, start, target, max_depth=4):
    """Find a directed prerequisite route, never infer a new direct edge."""
    if type(max_depth) is not int or not 1<=max_depth<=MAX_DEPTH:
        raise ValueError("Depth must be 1..8")
    base={"from":start,"to":target,"inferred_relation":None,"path":[]}
    if start not in records or target not in records:
        return {**base,"status":"not_in_retrieval"}
    if start==target:
        return {**base,"status":"same_record"}
    adj=defaultdict(list)
    for link in links:
        if link["relation"]=="prerequisite_for":
            adj[link["from"]].append(link)
    for edges in adj.values():
        edges.sort(key=lambda e:(e["to"],e["id"]))
    # Breadth-first traversal yields a shortest documented path.
    queue=deque([(start,[])])
    visited={start}
    truncated=False
    while queue:
        current,path=queue.popleft()
        if len(path)>=max_depth:
            if any(edge["to"] not in visited for edge in adj[current]):
                truncated=True
            continue
        for edge in adj[current]:
            nxt=edge["to"]
            if nxt in visited:
                continue
            if len(visited)>=MAX_VISITED:
                return {**base,"status":"search_limit"}
            visited.add(nxt)
            new_path=path+[edge]
            if nxt==target:
                return {**base,"status":"documented_path",
                        "steps":len(new_path),
                        "path":[{"from_title":records[e["from"]]["title"],
                                 "to_title":records[e["to"]]["title"],
                                 "link":e} for e in new_path],
                        "message":"En dokumentert læringssti, ikke bevis for en ny direkte sammenheng."}
            queue.append((nxt,new_path))
    return {**base,"status":"search_limit" if truncated else "no_documented_path"}


def prerequisites(links,records,target,max_depth=4):
    """Return a finite topological plan or abstain on cycles/truncation."""
    if type(max_depth) is not int or not 1<=max_depth<=MAX_DEPTH:
        raise ValueError("Depth must be 1..8")
    base={"target":target,"sequence":[],"evidence":[],"inferred_relation":None}
    if target not in records:
        return {**base,"status":"not_in_retrieval"}
    incoming=defaultdict(list)
    for edge in links:
        if edge["relation"]=="prerequisite_for":
            incoming[edge["to"]].append(edge)
    for edges in incoming.values():
        edges.sort(key=lambda e:(e["from"],e["id"]))
    # Discover all ancestors within depth, using minimum distances.
    distances={target:0}
    queue=deque([target])
    while queue:
        node=queue.popleft()
        for edge in incoming[node]:
            prev=edge["from"]
            if prev in distances:
                continue
            if len(distances)>=MAX_VISITED or distances[node]>=max_depth:
                return {**base,"status":"search_limit"}
            distances[prev]=distances[node]+1
            queue.append(prev)
    # Topological order: every explicit prerequisite occurs before its target.
    edges=[e for e in links if e["relation"]=="prerequisite_for"
           and e["from"] in distances and e["to"] in distances]
    outgoing=defaultdict(list)
    degree={node:0 for node in distances}
    for edge in edges:
        outgoing[edge["from"]].append(edge["to"])
        degree[edge["to"]]+=1
    import heapq
    ready=[node for node,n in degree.items() if n==0]
    heapq.heapify(ready)
    order=[]
    while ready:
        node=heapq.heappop(ready)
        order.append(node)
        for nxt in sorted(outgoing[node]):
            degree[nxt]-=1
            if degree[nxt]==0:
                heapq.heappush(ready,nxt)
    if len(order)!=len(distances):
        return {**base,"status":"cyclic_prerequisites"}
    return {**base,"status":"documented_plan" if edges else "no_documented_prerequisites",
            "sequence":[{"record_id":node,"title":records[node]["title"]} for node in order],
            "evidence":sorted(edges,key=lambda e:e["id"]),
            "message":"Rekkefølgen følger registrerte forutsetninger. Den er ikke en fullstendig fagplan."}


def run(root,corpus_id,bundle,target,start=None,max_depth=4,allow_demo=False):
    rows,mode=load_rows(root,corpus_id,allow_demo)
    _,records=build_graph(rows)
    links=validate_links(bundle,corpus_id,records)
    result=(study_path(links,records,start,target,max_depth) if start is not None
            else prerequisites(links,records,target,max_depth))
    return {"format":"aha-study-reasoning-v1","corpus_id":corpus_id,"mode":mode,**result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("corpus_id")
    p.add_argument("bundle",type=Path)
    p.add_argument("target")
    p.add_argument("--start")
    p.add_argument("--max-depth",type=int,default=4)
    p.add_argument("--allow-demo",action="store_true")
    a=p.parse_args()
    bundle=json.loads(a.bundle.read_text(encoding="utf-8"))
    print(json.dumps(run(a.corpus,a.corpus_id,bundle,a.target,a.start,a.max_depth,a.allow_demo),
                     ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
