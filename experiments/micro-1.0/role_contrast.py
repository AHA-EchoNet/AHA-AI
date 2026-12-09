"""Diagnostic baselines and a small Bokmål role-reversal development check."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import torch

from evaluate import answer_line, load_exam, load_validation_questions, normalized
from aha_tokenizer import checked_trainer_rows
from generate import generate, open_model
from knowledge import quiz_prompt

# A and B preserve the ordered people and objects. Only who does what changes.
# The index says which (person, object) combination performed the queried action in A.
PAIRS = (
    ("skuffen", ("Ada", "Nora"), ("kartet", "kompasset"), 1,
     "Ada la kartet på hylla. Nora la kompasset i skuffen.",
     "Ada la kartet i skuffen. Nora la kompasset på hylla.",
     "Hvem la noe i skuffen?", "Hva ble lagt i skuffen?"),
    ("sekken", ("Emil", "Mina"), ("pennen", "linjalen"), 0,
     "Pennen la Emil i sekken. Linjalen la Mina på pulten.",
     "Pennen la Emil på pulten. Linjalen la Mina i sekken.",
     "Hvem la noe i sekken?", "Hva ble lagt i sekken?"),
    ("ikke-inn", ("Iben", "Ylva"), ("koppen", "skålen"), 1,
     "Iben satte ikke koppen inn. Ylva satte skålen inn.",
     "Iben satte koppen inn. Ylva satte ikke skålen inn.",
     "Hvem satte noe inn?", "Hva ble satt inn?"),
    ("inn-ut", ("Lea", "Oda"), ("plakaten", "esken"), 0,
     "Lea bar inn plakaten. Oda bar ut esken.",
     "Lea bar ut plakaten. Oda bar inn esken.",
     "Hvem bar noe inn?", "Hva ble båret inn?"),
    ("opp-ned", ("Vetle", "Ask"), ("lappen", "bildet"), 0,
     "Vetle hengte opp lappen. Ask tok ned bildet.",
     "Vetle tok ned lappen. Ask hengte opp bildet.",
     "Hvem hengte opp noe?", "Hva ble hengt opp?"),
    ("sendt-levert", ("Jonas", "Ivar"), ("brevet", "kortet"), 1,
     "Brevet ble levert av Jonas. Kortet ble sendt av Ivar.",
     "Brevet ble sendt av Jonas. Kortet ble levert av Ivar.",
     "Hvem sendte noe?", "Hva ble sendt?"),
)


def words(text):
    return re.findall(r"[^\W\d_]+", text.casefold(), flags=re.UNICODE)


def quoted_context(question):
    match = re.search(r"«([^»]+)»", question)
    if not match:
        raise ValueError("Diagnostic needs a quoted source sentence")
    return words(match[1])


def fit_position_rule(rows):
    # This intentionally simplistic baseline applies only to the existing
    # synthetic practice format. Learn the name vocabulary and skip words
    # from paired TRAINING questions, never from validation or test answers.
    scenarios = {}
    for row in rows:
        if row["kind"] != "quiz":
            continue
        if row["split"] != "train":
            raise ValueError("Position rule fits only training rows")
        scenario, key = row["id"].rsplit(":quiz:", 1)
        if key not in ("person", "object") or key in scenarios.setdefault(scenario, {}):
            raise ValueError("Unexpected practice question type")
        scenarios[scenario][key] = row["qa"]
    if not scenarios:
        raise ValueError("No practice training questions")
    names, skip = set(), set()
    for pair in scenarios.values():
        if set(pair) != {"person", "object"}:
            raise ValueError("Incomplete practice question pair")
        context = quoted_context(pair["person"]["question"])
        if context != quoted_context(pair["object"]["question"]):
            raise ValueError("Practice questions do not share a sentence")
        person, obj = (normalized(pair[role]["answer"]) for role in ("person", "object"))
        p, o = context.index(person), context.index(obj)
        if o <= p:
            raise ValueError("Training practice template has unexpected order")
        names.add(person)
        skip.update(context[p+1:o])
    return names, skip


def position_predict(question, role, rule):
    names, skip = rule
    context = quoted_context(question)
    p = next((i for i, word in enumerate(context) if word in names), None)
    if p is None:
        return ""
    if role == "person":
        return context[p]
    return next((word for word in context[p+1:] if word not in skip), "")


def position_scores(frozen_corpus):
    cid, mode, train, _ = checked_trainer_rows(frozen_corpus, "train")
    if mode != "demo":
        raise ValueError("Use the original synthetic practice bundle")
    rule = fit_position_rule(train)
    report = {}
    for split, loader in (("validation", load_validation_questions), ("test", load_exam)):
        groups = {"person": [], "object": []}
        for row in loader(frozen_corpus, cid, mode):
            role = row["id"].rsplit(":", 1)[1]
            qa = row["qa"]
            groups[role].append(normalized(position_predict(qa["question"], role, rule))
                                == normalized(qa["answer"]))
        report[split] = {role: {"correct": sum(group), "questions": len(group)}
                         for role, group in groups.items()}
    return {"method": "position-rule-fit-on-practice-training-only",
            "corpus_id": cid, "scores": report}


def cases():
    for pair, people, objects, index, first, second, person_q, object_q in PAIRS:
        for variant, scene, answer in (("A", first, index), ("B", second, 1-index)):
            for role, candidates, question in (("person", people, person_q),
                                                ("object", objects, object_q)):
                yield {"pair": pair, "variant": variant, "role": role,
                       "prompt": quiz_prompt(f"«{scene}» {question}"),
                       "answer": candidates[answer], "choices": candidates,
                       "scene": scene}


def score_contrast(predict):
    roles = {"person": [], "object": []}
    groups = {}
    for case in cases():
        answer = normalized(answer_line(predict(case)))
        ok = bool(answer) and answer == normalized(case["answer"])
        roles[case["role"]].append(ok)
        pair = groups.setdefault(case["pair"], {"person": [], "object": []})
        pair[case["role"]].append(ok)
    return {"questions": sum(len(rows) for rows in roles.values()),
            "pairs": len(groups),
            "per_role": {role: {"correct": sum(rows), "questions": len(rows),
                                "both_correct": sum(all(pair[role]) for pair in groups.values())}
                         for role, rows in roles.items()},
            "pairs_all_four_correct": sum(all(all(results) for results in pair.values())
                                          for pair in groups.values())}


def contrast_scores(checkpoint, tokenizer):
    torch.set_num_threads(2)
    model, tok, meta = open_model(checkpoint, tokenizer)
    block = model.config["block"]
    prompts = {case["prompt"]: 1+len(tok.encode(case["prompt"])) for case in cases()}
    count = 12
    if max(prompts.values())+count-1 > block:
        raise ValueError("The full context cannot fit through every answer step")
    def predict(case):
        return generate(model, tok, case["prompt"], count=count, temperature=0)["continuation"]
    return {"method": "role-contrast-development-v1", "context": block,
            "longest_prompt_tokens": max(prompts.values()), "prompts_fit": len(prompts),
            "generated_token_limit": count,
            "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
            "quiz_tokenization": meta["quiz_tokenization"],
            "first_candidate_control": score_contrast(lambda case: case["choices"][0]),
            "model": score_contrast(predict)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    position = commands.add_parser("position")
    position.add_argument("frozen_corpus", type=Path)
    contrast = commands.add_parser("contrast")
    contrast.add_argument("checkpoint", type=Path)
    contrast.add_argument("tokenizer", type=Path)
    args = parser.parse_args()
    result = (position_scores(args.frozen_corpus) if args.command == "position"
              else contrast_scores(args.checkpoint, args.tokenizer))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
