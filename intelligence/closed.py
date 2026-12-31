"""Separate export and grading from model inference."""
import json
import sys
from pathlib import Path
from evaluate import cases, version


def questions():
    return [(q, answer) for q, _, answer, _ in cases() if q["mode"] == "closed"]


def grade(rows):
    expected = questions()
    if [r["id"] for r in rows] != [q["id"] for q, _ in expected]:
        raise ValueError("Missing or unordered predictions")
    answers = [r["answer"] for r in rows]
    right = [a == key for a, (_, key) in zip(answers, expected)]
    return dict(correct=sum(right), pairs=sum(all(right[i:i+2]) for i in range(0,len(right),2)),
                switches=sum(a != b for a,b in zip(answers[::2], answers[1::2])),
                answers=answers)


if __name__ == "__main__":
    if sys.argv[1:] == ["export"]:
        for q, _ in questions():
            print(json.dumps(q))
    else:
        print("BANK", version)
        print("FIRST", grade([dict(id=q["id"], answer=q["options"][0]) for q,_ in questions()]))
        for path in sys.argv[1:]:
            result = json.loads(Path(path).read_text())
            print("MICRO", result["seed"], result["step"], grade(result["predictions"]))
