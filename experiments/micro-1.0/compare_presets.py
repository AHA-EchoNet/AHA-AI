"""Compare presets on the same synthetic corpus and validation questions."""
import argparse
import json
from pathlib import Path

from train import train
from generate import generate, open_model
from evaluate import assess, load_validation_questions


def run(corpus, tokenizer, out, steps=150, batch=8, seed=42):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    results=[]
    for preset in ("small","wide","wide-long"):
        folder=out/preset
        report=train(corpus,tokenizer,folder,steps=steps,batch_size=batch,seed=seed,
                     allow_demo=True,preset=preset)
        model,tok,meta=open_model(folder/"micro-best.pt",tokenizer)
        rows=load_validation_questions(corpus,meta["corpus_id"],meta["mode"])
        evaluation=assess(rows,lambda prompt:generate(model,tok,prompt,count=12,temperature=0))
        results.append({"preset":preset,"config":report["config"],"parameters":report["parameters"],
                        "corpus_id":report["corpus_id"],"tokenizer_sha256":report["tokenizer_sha256"],
                        "steps":steps,"batch_size":batch,"seed":seed,
                        "tokens_processed":report["tokens_processed"],
                        "validation_tokens":report["validation_tokens"],
                        "best_validation_step":report["best_validation_step"],
                        "best_validation_loss":report["best_validation_loss"],
                        "final_validation_loss":report["final_validation_loss"],
                        "validation_questions":evaluation["questions"],
                        "validation_correct":evaluation["correct"],
                        "validation_empty":evaluation["empty_count"]})
    output={"mode":"demo","evaluation_split":"validation","runs":results,
            "note":"Equal steps and batch size, not equal compute; context changes window sampling. No final exam used."}
    (out/"comparison.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    return output


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("tokenizer",type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--steps",type=int,default=150)
    a=p.parse_args()
    # This public experiment is explicitly restricted to synthetic data.
    manifest=json.loads((a.corpus/"manifest.json").read_text())
    if manifest["mode"]!="demo":
        raise ValueError("Comparison accepts synthetic demo corpora only")
    print(json.dumps(run(a.corpus,a.tokenizer,a.out,a.steps),indent=2))
