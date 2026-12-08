"""Build a public-safe static demo from the fixed synthetic fixture only."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from aha_assistant import load_index, STOP
from freeze_corpus import freeze

HERE=Path(__file__).resolve().parent
DEMO=HERE.parents[1]/"knowledge"/"examples"/"demo.jsonl"


def build(out):
    out=Path(out)
    if out.exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"corpus"
        report=freeze([DEMO],root,demo=True)
        rows,mode=load_index(root,report["corpus_id"],True)
        if mode!="demo" or any(
            not r["id"].startswith("demo-") or
            urlparse(r["source"]["url"]).hostname!="example.invalid"
            or r["split"]!="train" or r["kind"]=="quiz"
            for r in rows):
            raise ValueError("Only synthetic demo retrieval rows may be exported")
        # No exam data, model weights, source credentials or production corpus.
        data={"mode":"demo","corpus_id":report["corpus_id"],
              "stopwords":sorted(STOP),
              "rows":[{k:r[k] for k in ("id","title","kind","text")} for r in rows]}
        out.mkdir(parents=True,exist_ok=False)
        for name in ("index.html","app.js","search.js","style.css"):
            shutil.copyfile(HERE/"static_demo"/name,out/name)
        (out/"data.js").write_text("globalThis.AHA_DEMO = "+
                                  json.dumps(data,ensure_ascii=True)+";\n",encoding="utf-8")
        (out/".nojekyll").touch()
        return {"mode":"demo","records":len(rows),"corpus_id":report["corpus_id"]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(json.dumps(build(p.parse_args().out),indent=2))
