"""Reproducible synthetic retrieval benchmark, not a production latency claim."""
import json
from pathlib import Path
import platform
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from aha_assistant import ask, VerifiedIndexCache, sha, INDEX

SIZES=(100,1000,5000)
REPEATS=5


def fixture(root,size):
    rows=[dict(id=f"fixture-{i}",kind="subject",title=f"Fiktivt emne {i}",
               text=f"Dette er syntetisk undervisningstekst om emne {i}. "
                    "Et eksempel undersøker sammenhengen mellom dokumentasjon, "
                    "kontekst, tolkning og alternative forklaringer.",
               split="train",source=dict(url="https://example.invalid/benchmark",
               revision="synthetic-v1",rights="Fictional benchmark",reviewer="fixture"))
          for i in range(size)]
    raw="".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows).encode()
    target=root/INDEX
    target.parent.mkdir(parents=True)
    target.write_bytes(raw)
    manifest=json.dumps(dict(format="aha-corpus-v1",mode="demo",
        files={INDEX:dict(sha256=sha(raw),bytes=len(raw))}),sort_keys=True).encode()
    (root/"manifest.json").write_bytes(manifest)
    (root/"manifest.sha256").write_text(sha(manifest)+"\n")
    return sha(manifest),len(raw)


def measure(root,size):
    cid,byte_count=fixture(root,size)
    cache=VerifiedIndexCache(root,cid,True)
    start=perf_counter()
    cache.read(root,cid,True)
    setup=perf_counter()-start
    questions=[("dokumentasjon kontekst",None),("Fiktivt emne 1","Fiktivt emne 1"),
               ("kvantebananzxyz",None),("Hvem fant?",None)]
    direct,cached=[],[]
    for repeat in range(REPEATS):
        for question,topic in questions:
            results={}
            # Alternate order to reduce warm filesystem/cache bias.
            for use_cache in (False,True) if repeat%2==0 else (True,False):
                start=perf_counter()
                result=ask(root,cid,question,True,topic=topic,index_cache=cache if use_cache else None)
                elapsed=perf_counter()-start
                (cached if use_cache else direct).append(elapsed)
                results[use_cache]=result
            if results[False]!=results[True]:
                raise ValueError("Cached search changed response")
    return dict(records=size,index_bytes=byte_count,paired_queries=len(cached),
                setup_ms=round(setup*1000,3),uncached_median_ms=round(median(direct)*1000,3),
                cached_median_ms=round(median(cached)*1000,3),
                speed_ratio=round(median(direct)/median(cached),3),
                exact_response_equivalence=True,full_checksum_each_request=True)


if __name__=="__main__":
    with TemporaryDirectory() as td:
        report=dict(format="aha-retrieval-benchmark-v1",synthetic_only=True,
                    python=platform.python_version(),results=[measure(Path(td)/str(n),n) for n in SIZES],
                    includes_model_inference=False,includes_browser=False,production_ready=False)
        print("AHA_RETRIEVAL_BENCHMARK "+json.dumps(report,sort_keys=True))
