"""Train and export only the fixed synthetic practice corpus to a browser demo."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

import torch
from train import train
from generate import open_model
from aha_tokenizer import BOS, EOS, PAD, fit
from norwegian_practice import write
from freeze_corpus import freeze
from build_static_demo import build

HERE=Path(__file__).resolve().parent


def export(out, reference):
    out=Path(out)
    reference=Path(reference)
    if out.exists() or reference.exists():
        raise FileExistsError("Use fresh output paths")
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        source=work/"practice.jsonl"
        write(source)
        corpus=work/"corpus"
        freeze([source],corpus,demo=True)
        tokenizer=work/"tokenizer.json"
        fit(corpus,tokenizer,512,allow_demo=True)
        report=train(corpus,tokenizer,work/"run",steps=150,batch_size=8,allow_demo=True)
        model,tok,meta=open_model(work/"run"/"micro-best.pt",tokenizer)
        if meta["mode"]!="demo" or model.config["width"]!=64:
            raise ValueError("Only the fixed synthetic small model may be exported")
        bundle={"format":"aha-browser-micro-v1","mode":"demo",
                "corpus_id":meta["corpus_id"],"config":model.config,
                "parameters":report["parameters"],"merges":tok.merges,
                "weights":{k:v.detach().cpu().flatten().tolist()
                           for k,v in model.state_dict().items() if k!="output.weight"}}
        cases=[]
        with torch.no_grad():
            for prompt in ("På biblioteket","Norsk språk","Æ Ø Å","x "*80):
                ids=[BOS]+tok.encode(prompt)
                expected=model(torch.tensor([ids[-model.config["block"]:]]))[0,-1].tolist()
                generated=[]
                for _ in range(8):
                    scores=model(torch.tensor([ids[-model.config["block"]:]]))[0,-1].clone()
                    scores[PAD]=scores[BOS]=-torch.inf
                    next_id=int(scores.argmax())
                    if next_id==EOS:
                        break
                    ids.append(next_id)
                    generated.append(next_id)
                cases.append({"prompt":prompt,"encoded":tok.encode(prompt),
                              "logits":expected,"generated":generated})
        build(out)
        (out/"micro-weights.js").write_text("globalThis.AHA_MICRO_WEIGHTS = "+
                     json.dumps(bundle,ensure_ascii=True,allow_nan=False,separators=(",",":"))+";\n",
                     encoding="utf-8")
        for name in ("micro-runtime.js","micro-worker.js","micro-ui.js"):
            shutil.copyfile(HERE/"static_demo"/name,out/name)
        page=out/"index.html"
        html=page.read_text(encoding="utf-8").replace(
            "form-action 'none'","form-action 'none'; worker-src 'self'").replace(
            '<script src="./app.js" defer></script>',
            '<script src="./app.js" defer></script>\n<script src="./micro-ui.js" defer></script>')
        html=html.replace("3.0 Alpha · Kildedemo","3.0 Alpha · Modellprototype").replace("AHA AI · 3.0 Alpha kildedemo","AHA AI · 3.0 Alpha modellprototype")
        html=html.replace('<p class="footnote">Kun demodata · Ingen modellgenerering · Spørsmål sendes ikke til en server</p>',
            '<section id="micro-panel"><h2>Prøv AHA Micro</h2><p>Eksperimentell tekst fra egne modellvekter. Ikke et faktasvar.</p>'
            '<label for="micro-prompt">Tekststart</label><textarea id="micro-prompt" rows="2" maxlength="2000">På biblioteket</textarea>'
            '<button id="micro-run" type="button">Generer tekst lokalt</button><p id="micro-output" role="status"></p></section>'
            '<p class="footnote">Demodata · Ingen spørsmål sendes til en server</p>')
        page.write_text(html,encoding="utf-8")
        with (out/"style.css").open("a",encoding="utf-8") as f:
            f.write("\n#micro-panel{margin-top:2rem;padding:1rem;border:1px solid var(--line);border-radius:1rem}#micro-output{white-space:pre-wrap;overflow-wrap:anywhere}\n")
        reference.write_text(json.dumps({"cases":cases,"training":report},ensure_ascii=False,
                                        allow_nan=False),encoding="utf-8")
        return {"parameters":report["parameters"],"mode":"demo","cases":len(cases),
                "weight_bytes":(out/"micro-weights.js").stat().st_size}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(export(a.out,a.reference),indent=2))
