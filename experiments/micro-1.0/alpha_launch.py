"""One-command, temporary, loopback-only 5.0 synthetic alpha.

No download, publication, reviewed corpus import or persistent session data.
Requires a trusted local checkout of the pinned upstream insight modules.
"""
import argparse
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from aha_web import make_server
from freeze_corpus import freeze, verify

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"
CORPUS_ID="a82481f5f0c0d02bdd644623ac233e2d3a6a422187396ad0bdf59af71f1232cd"

def prepare_demo(work):
    root=Path(work)/"corpus"
    report=freeze([DEMO],root,demo=True)
    if report["corpus_id"]!=CORPUS_ID or verify(root)["mode"]!="demo":
        raise ValueError("Synthetic demo corpus differs from verified 4.9.9 fixture")
    return root

def prepare_model(root,work):
    from aha_tokenizer import fit
    from train import train
    from generate import open_model, generate
    import torch
    tokenizer=Path(work)/"tokenizer.json"
    out=Path(work)/"weights"
    fit(root,tokenizer,vocab_size=512,allow_demo=True)
    train(root,tokenizer,out,steps=25,batch_size=4,seed=42,
          preset="wide-long",allow_demo=True)
    model,tok,meta=open_model(out/"micro-best.pt",tokenizer)
    if meta["mode"]!="demo" or meta["corpus_id"]!=CORPUS_ID:
        raise ValueError("Synthetic model identity mismatch")
    torch.set_num_threads(2)
    return (lambda prompt:generate(model,tok,prompt,count=16,temperature=0),
            lambda prompt:1+len(tok.encode(prompt))+16<=model.config["block"])

@contextmanager
def launch(upstream,port=8765,with_model=False):
    upstream=Path(upstream).resolve(strict=True)
    if not upstream.is_dir():
        raise ValueError("Expected trusted upstream checkout directory")
    if type(port) is not int or not 0<=port<=65535 or type(with_model) is not bool:
        raise ValueError("Invalid local launch options")
    with TemporaryDirectory(prefix="aha-alpha-") as temp:
        root=prepare_demo(temp)
        predict,budget=prepare_model(root,temp) if with_model else (None,None)
        with make_server(root,CORPUS_ID,allow_demo=True,port=port,
                         predict=predict,budget=budget,
                         insight_demo_root=upstream,reading_demo=True) as server:
            yield server

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream",required=True,type=Path)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--with-model",action="store_true",
                   help="Explicitly train a tiny synthetic draft model locally")
    a=p.parse_args()
    with launch(a.upstream,a.port,a.with_model) as server:
        print(f"AHA AI 5.0 Alpha: http://127.0.0.1:{server.server_port}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__=="__main__":
    main()
