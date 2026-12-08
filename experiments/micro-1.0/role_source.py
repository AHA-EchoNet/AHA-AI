"""Answer from one checksum-verified AHA retrieval record, never the exam bank."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from role_evidence import source_answer
from role_auto import answer_unmarked

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"knowledge"))
from knowledge import citations

INDEX = "retrieval/search.jsonl"
ANNOTATION_FORMAT = "aha-role-spans-v1"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verified_record(root, corpus_id, record_id, allow_demo):
    root = Path(root)
    raw = (root/"manifest.json").read_bytes()
    if sha(raw) != corpus_id or (root/"manifest.sha256").read_text().strip() != corpus_id:
        raise ValueError("Annotation corpus checksum mismatch")
    manifest = json.loads(raw)
    if manifest["format"] != "aha-corpus-v1":
        raise ValueError("Unsupported corpus format")
    mode = manifest["mode"]
    if mode != "reviewed" and not (allow_demo and mode == "demo"):
        raise ValueError("Use a reviewed corpus or explicitly opt into a synthetic demo")
    raw = (root/INDEX).read_bytes()
    info = manifest["files"][INDEX]
    if len(raw) != info["bytes"] or sha(raw) != info["sha256"]:
        raise ValueError("Retrieval index checksum mismatch")
    rows = [row for line in raw.splitlines() if line.strip()
            if (row := json.loads(line))["id"] == record_id]
    if not rows:
        return None,mode
    if len(rows) != 1 or rows[0]["split"] != "train" or rows[0]["kind"] == "quiz":
        raise ValueError("Record is not an eligible source in the retrieval index")
    return rows[0],mode


def insert_spans(text, bundle):
    if sha(text.encode("utf-8")) != bundle["text_sha256"]:
        raise ValueError("Annotation text checksum mismatch")
    spans = bundle["spans"]
    if not isinstance(spans,list) or len(spans) != 4 or any(not isinstance(s,dict) for s in spans):
        raise ValueError("Provide four source spans")
    checked = []
    for span in spans:
        start,end,role = (span.get(k) for k in ("start","end","role"))
        if (type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text)
                or role not in ("p","o")
                or not text[start:end] or text[start:end] != span.get("text")):
            raise ValueError("A span does not match the exact source")
        checked.append((start,end,role))
    if [role for _,_,role in checked].count("p") != 2:
        raise ValueError("Provide exactly two people and two objects")
    if "[" in text or "]" in text:
        raise ValueError("The source must not contain annotation brackets")
    output = []
    last = 0
    for start,end,role in sorted(checked):
        if last > start:
            raise ValueError("Source spans overlap")
        output.extend((text[last:start],f"[{role}:{text[start:end]}]"))
        last = end
    return "".join(output)+text[last:]


def answer_from_record(root, bundle, question, allow_demo=False):
    if not isinstance(bundle,dict) or bundle.get("format") != ANNOTATION_FORMAT:
        raise ValueError("Unsupported annotation format")
    corpus_id,record_id = bundle["corpus_id"],bundle["record_id"]
    row,mode = verified_record(root,corpus_id,record_id,allow_demo)
    base = {"corpus_id":corpus_id,"record_id":record_id,"corpus_mode":mode}
    if row is None:
        return {**base,"status":"not_in_retrieval"}
    result = source_answer(insert_spans(row["text"],bundle),question)
    return cited_result(row,result,base)


def answer_unmarked_record(root, corpus_id, record_id, question, allow_demo=False):
    row,mode = verified_record(root,corpus_id,record_id,allow_demo)
    base = {"corpus_id":corpus_id,"record_id":record_id,"corpus_mode":mode}
    if row is None:
        return {**base,"status":"not_in_retrieval"}
    result = answer_unmarked(row["text"],question)
    return cited_result(row,result,base)


def cited_result(row, result, base):
    if result["status"] in ("answered","ambiguous"):
        refs = [{"url":a["source"]["url"],"revision":a["source"]["revision"],
                 **({"origin":a["origin"]} if "origin" in a else {})}
                for a in citations(row)]
        result.update(title=row["title"],citations=refs)
    return {**base,**result}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("annotations_or_record",help="annotation JSON file, or a record ID with --infer-spans")
    p.add_argument("question")
    p.add_argument("--allow-demo",action="store_true")
    p.add_argument("--infer-spans",action="store_true")
    p.add_argument("--corpus-id",help="required frozen manifest hash when locating spans automatically")
    a = p.parse_args()
    if a.infer_spans != bool(a.corpus_id):
        p.error("--infer-spans and --corpus-id must be supplied together")
    try:
        if a.infer_spans:
            result = answer_unmarked_record(a.corpus,a.corpus_id,a.annotations_or_record,
                                            a.question,a.allow_demo)
        else:
            bundle = json.loads(Path(a.annotations_or_record).read_text(encoding="utf-8"))
            result = answer_from_record(a.corpus,bundle,a.question,a.allow_demo)
    except (ValueError, OSError, KeyError, TypeError) as err:
        p.error(str(err))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
