"""Convert explicitly reviewed History Go quiz records into AHA Knowledge JSONL."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote

from knowledge import clean, normalize


def candidates(doc, layout):
    if layout not in ("sets", "cards"):
        raise ValueError("Unsupported quiz layout")
    result = {}
    for section in doc[layout]:
        parent = clean(section["set_id" if layout == "sets" else "card_id"])
        # Older canonical quiz sets have a stable set_id but no display title.
        # Use that exact source identifier as the review label; it is not a
        # new fact, Knowledge-ID, or synthesized title. Cards still require
        # their explicit title, and an explicitly empty title is invalid.
        title = parent if layout == "sets" and "title" not in section else clean(section["title"])
        for question in section["questions"]:
            key = clean(question["id"] if layout == "sets" else
                        f'{parent}:{question["number"]}')
            if key in result:
                raise ValueError(f"Duplicate question key: {key}")
            options = question["options"]
            index = question["answerIndex"]
            answer = clean(question["answer"])
            if (not isinstance(options, list) or len(options) < 2
                    or any(not isinstance(v, str) for v in options)
                    or type(index) is not int or not 0 <= index < len(options)
                    or clean(options[index]) != answer):
                raise ValueError(f"Inconsistent answer index: {key}")
            result[key] = {
                "title": title,
                "question": clean(question["question"]),
                "answer": answer,
                "explanation": clean(question["knowledge"]),
                "knowledge_unit": clean(question["primary_knowledge_unit_id"]),
                "source_question_id": question.get("sourceQuestionId", question.get("id")),
            }
    return result


def export(raw, review):
    if hashlib.sha256(raw).hexdigest() != review["sha256"]:
        raise ValueError("Source file digest differs from reviewed bytes")
    revision = review["revision"]
    path = review["path"]
    layout = review["layout"]
    prefix = "data/quiz/" if layout == "sets" else "data/quizcards/"
    if (not re.fullmatch(r"[0-9a-f]{40}", revision)
            or not path.startswith(prefix) or not path.endswith(".json")
            or any(s in ("", ".", "..") for s in path.split("/"))):
        raise ValueError("Source must have a pinned revision and allowed quiz path")
    source_url = ("https://github.com/Paradispartiet/History-Go/blob/"
                  + revision + "/" + quote(path, safe="/"))
    questions = candidates(json.loads(raw), layout)
    selected = review["questions"]
    if not isinstance(selected, dict) or not selected:
        raise ValueError("Select explicitly reviewed questions")
    rows = []
    for key, decision in sorted(selected.items()):
        if key not in questions:
            raise ValueError(f"Unknown reviewed question: {key}")
        if any(decision.get(flag) is not True for flag in (
                "training_approved", "redistribution_approved", "public_content")):
            raise ValueError(f"Rights or privacy review incomplete: {key}")
        facts = decision["canonical_fact_ids"]
        if not isinstance(facts, list) or not facts:
            raise ValueError(f"Reviewed fact IDs required: {key}")
        q = questions[key]
        stable_id = hashlib.sha256((path + "#" + key).encode()).hexdigest()
        row = {
            "id": "history-go:quiz:" + stable_id,
            "kind": "quiz",
            "language": "nb",
            "title": q["title"],
            "group_id": clean(decision["group_id"]),
            "canonical_fact_ids": facts,
            "approved": True,
            "public_content": True,
            "source": {"url": source_url, "revision": revision,
                       "rights": clean(decision["rights"]),
                       "reviewer": clean(decision["reviewer"])},
            "content": {k: q[k] for k in ("question", "answer", "explanation")},
            "origin": {"question_key": key, "knowledge_unit": q["knowledge_unit"],
                       "source_question_id": q["source_question_id"]},
        }
        normalize(row)
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rows = export(args.input.read_bytes(), json.loads(args.review.read_text(encoding="utf-8")))
    with args.out.open("x", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Exported {len(rows)} reviewed questions")


if __name__ == "__main__":
    main()
