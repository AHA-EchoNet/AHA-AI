"""Read-only diagnostics for synthetic Micro writing outputs, including a copy control."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "knowledge"))
from academy_writing_expansion import FIXTURE, EXPANSION, combine
from academy_writing_intake import fingerprint


def words(text):
    return re.findall(r"\w+(?:[-’']\w+)*", text.casefold(), re.UNICODE)


def numbers(text):
    return set(re.findall(r"\d+(?:[.,]\d+)?", text))


def overlap(a,b):
    a,b=Counter(words(a)),Counter(words(b))
    common=sum((a & b).values())
    n=sum(a.values())+sum(b.values())
    return 2*common/n if n else 0.0


def diagnostics(task,body,train_texts):
    tokens=words(body)
    trigrams=list(zip(tokens,tokens[1:],tokens[2:]))
    source=" ".join(task[k] for k in ("brief","before","feedback"))
    return dict(nonempty=bool(tokens),words=len(tokens),
                reference_overlap=overlap(body,task["after"]),
                original_overlap=overlap(body,task["before"]),
                anchor_present=task["required_after"] in body,
                unchanged=body.strip()==task["before"].strip(),
                exact_reference=body.strip()==task["after"].strip(),
                exact_training_revision=" ".join(tokens) in train_texts and bool(tokens),
                repeated_trigram_fraction=(len(trigrams)-len(set(trigrams)))/len(trigrams) if trigrams else 0.0,
                novel_numeric_strings=sorted(numbers(body)-numbers(source)))


def summarize(rows):
    n=len(rows)
    return dict(count=n,nonempty=sum(r["nonempty"] for r in rows),
                anchors=sum(r["anchor_present"] for r in rows),
                unchanged=sum(r["unchanged"] for r in rows),
                exact_references=sum(r["exact_reference"] for r in rows),
                exact_training_revisions=sum(r["exact_training_revision"] for r in rows),
                rows_with_novel_numbers=sum(bool(r["novel_numeric_strings"]) for r in rows),
                mean_reference_overlap=sum(r["reference_overlap"] for r in rows)/n,
                mean_original_overlap=sum(r["original_overlap"] for r in rows)/n,
                mean_repeated_trigram_fraction=sum(r["repeated_trigram_fraction"] for r in rows)/n)


def evaluate(report,parts):
    if (report.get("format")!="aha-writing-micro-3.2" or report.get("mode")!="synthetic-only"
            or report.get("production_ready") is not False
            or report.get("independent_evaluation") is not False
            or report.get("train_sha256")!=fingerprint(parts["train"])
            or report.get("holdout_sha256")!=fingerprint(parts["holdout"])):
        raise ValueError("Report and frozen curriculum do not match")
    tasks={r["id"]:r for r in parts["holdout"]}
    train_texts={" ".join(words(r["after"])) for r in parts["train"]}
    result={}
    for phase in ("before","after","copy_control"):
        if phase=="copy_control":
            generated=[dict(id=id,text=r["before"],valid_utf8=True) for id,r in tasks.items()]
        else:
            generated=report[phase]["generation"]["rows"]
        if (len(generated)!=len(tasks) or {r["id"] for r in generated}!=set(tasks)):
            raise ValueError("Expected one output for every holdout task")
        rows=[]
        for sample in generated:
            if not isinstance(sample["text"],str) or type(sample["valid_utf8"]) is not bool:
                raise ValueError("Malformed sample")
            task=tasks[sample["id"]]
            body=sample["text"] if sample["valid_utf8"] else ""
            rows.append(dict(id=task["id"],category=task["category"],
                             text=body,valid_utf8=sample["valid_utf8"],
                             **diagnostics(task,body,train_texts)))
        result[phase]=dict(summary=summarize(rows),rows=rows,
                           by_category={c:summarize([r for r in rows if r["category"]==c])
                                        for c in sorted({r["category"] for r in rows})})
    return dict(format="aha-writing-diagnostics-3.3",source_report_sha256=fingerprint(report),
                results=result,independent_evaluation=False,facts_verified=False,
                training_authorized=False,production_ready=False,
                limitations=["Word overlap and anchors do not measure meaning or editorial quality.",
                             "Novel numeric strings are review flags, not verified factual errors.",
                             "Copying the original can score well without correcting anything.",
                             "Exact duplication checks do not prove originality."])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    result=evaluate(json.loads(args.report.read_text(encoding="utf-8")),
                    combine(FIXTURE.read_bytes(),EXPANSION.read_bytes()))
    with args.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print("AHA_WRITING_DIAGNOSTICS "+json.dumps({k:v["summary"] for k,v in result["results"].items()},sort_keys=True))
    for r in result["results"]["after"]["rows"]:
        print("AHA_WRITING_SAMPLE "+json.dumps({k:r[k] for k in ("id","category","text","anchor_present","exact_training_revision")},ensure_ascii=False))


if __name__=="__main__":
    main()
