"""Closed-book, exact-match evaluation for experimental AHA Micro."""
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

import torch
from generate import generate, open_model
from aha_tokenizer import checked_trainer_rows
from knowledge import quiz_prompt


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split()).strip(" .!?;:")


def answer_line(continuation):
    text = continuation.strip()
    # The model is asked to finish the answer line, not repeat the prompt.
    line = text.splitlines()[0] if text else ""
    return re.split(r"(?i)\bForklaring:", line, maxsplit=1)[0].strip()


def text_metrics(sample):
    text = sample["continuation"]
    words = re.findall(r"[^\W\d_]+", text.casefold(), flags=re.UNICODE)
    trigrams = list(zip(words, words[1:], words[2:]))
    return {"valid_utf8": sample["valid_utf8"], "characters": len(text),
            "words": len(words), "empty": not bool(text.strip()),
            "repeated_trigram_fraction": (1-len(set(trigrams))/len(trigrams)) if trigrams else None}


def load_exam(root, expected_corpus_id, expected_mode):
    root = Path(root)
    raw = (root/"manifest.json").read_bytes()
    if sha(raw) != expected_corpus_id or sha(raw) != (root/"manifest.sha256").read_text().strip():
        raise ValueError("Exam corpus ID mismatch")
    manifest = json.loads(raw)
    if manifest["format"] != "aha-corpus-v1" or manifest["mode"] != expected_mode:
        raise ValueError("Exam corpus format or mode mismatch")
    name = "evaluation/exam.jsonl"
    data = (root/name).read_bytes()
    info = manifest["files"][name]
    if sha(data) != info["sha256"] or len(data) != info["bytes"]:
        raise ValueError("Exam checksum mismatch")
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    return validate_questions(rows, "test")


def load_validation_questions(root, expected_corpus_id, expected_mode):
    actual_id, mode, rows, _ = checked_trainer_rows(root, "validation")
    if actual_id != expected_corpus_id or mode != expected_mode:
        raise ValueError("Validation corpus ID or mode mismatch")
    return validate_questions([row for row in rows if row["kind"] == "quiz"], "validation")


def validate_questions(rows, split):
    ids = set()
    for row in rows:
        if (row["split"] != split or row["kind"] != "quiz"
                or row["id"] in ids or not row["qa"]["question"].strip()
                or not normalized(row["qa"]["answer"])):
            raise ValueError("Invalid held-out exam row")
        ids.add(row["id"])
    if not rows:
        raise ValueError("No held-out questions")
    return rows


def assess(rows, predict):
    results = []
    for row in rows:
        qa = row["qa"]
        # No gold answer, explanation, retrieval context or multiple choices is passed.
        prompt = quiz_prompt(qa["question"])
        sample = predict(prompt)
        answer = answer_line(sample["continuation"])
        correct = bool(normalized(answer)) and normalized(answer) == normalized(qa["answer"])
        results.append({"id": row["id"], "question": qa["question"],
                        "generated_answer": answer, "expected_answer": qa["answer"],
                        "exact_match": correct, "metrics": text_metrics(sample)})
    return {"questions": len(results), "correct": sum(r["exact_match"] for r in results),
            "exact_match_rate": sum(r["exact_match"] for r in results)/len(results),
            "valid_utf8_count": sum(r["metrics"]["valid_utf8"] for r in results),
            "empty_count": sum(r["metrics"]["empty"] for r in results), "items": results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus", type=Path)
    p.add_argument("checkpoint", type=Path)
    p.add_argument("tokenizer", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--count", type=int, default=40)
    p.add_argument("--split", choices=("validation","test"), default="test")
    p.add_argument("--allow-demo", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(2)
    model,tok,meta = open_model(args.checkpoint,args.tokenizer)
    if meta["mode"] != "reviewed" and not (meta["mode"]=="demo" and args.allow_demo):
        raise ValueError("Demo evaluation requires explicit opt-in")
    load_questions = load_exam if args.split == "test" else load_validation_questions
    rows = load_questions(args.corpus,meta["corpus_id"],meta["mode"])
    result = assess(rows,lambda prompt:generate(model,tok,prompt,count=args.count,temperature=0))
    result.update(mode=meta["mode"],corpus_id=meta["corpus_id"],
                  split=args.split,quiz_tokenization=meta["quiz_tokenization"],
                  checkpoint_sha256=sha(args.checkpoint.read_bytes()),
                  tokenizer_sha256=sha(args.tokenizer.read_bytes()),max_tokens=args.count,
                  method="closed-book-greedy-exact-match-v1")
    with args.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")
    # Print aggregate only; real exam answers must stay private.
    print(json.dumps({k:v for k,v in result.items() if k!="items"},indent=2))


if __name__ == "__main__":
    main()
