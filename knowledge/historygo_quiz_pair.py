"""Audit a pinned full quiz / QuizCard pair without exporting duplicate questions."""
from collections import Counter
from knowledge import clean
from historygo_quiz import candidates


def answer_signature(q):
    options = q["options"]
    index = q["answerIndex"]
    if not isinstance(options,list) or len(options)<2 or type(index) is not int or not 0<=index<len(options):
        raise ValueError("Invalid option list")
    values = [clean(v) for v in options]
    answer = clean(q["answer"])
    if len(set(values)) != len(values) or values[index] != answer:
        raise ValueError("Invalid answer or duplicate options")
    return clean(q["question"]), answer, tuple(sorted(values))


def audit_pair(full, cards, *, full_path):
    full_candidates = candidates(full,"sets")
    target = clean(full["targetId"])
    category = clean(full["categoryId"])
    if cards.get("targetId",target)!=target or cards.get("categoryId",category)!=category:
        raise ValueError("Mismatched collection target")
    by_id = {}
    for section in full["sets"]:
        for q in section["questions"]:
            if q.get("targetId",target)!=target or q.get("categoryId",category)!=category:
                raise ValueError("Mismatched full question target")
            key=clean(q["id"])
            by_id[key]=q
            answer_signature(q)
    seen=set()
    parents=set()
    counts=Counter()
    for card in cards["cards"]:
        card_id=clean(card["card_id"])
        if card_id in parents or card.get("targetId",cards.get("targetId"))!=target:
            raise ValueError("Duplicate card or mismatched card target")
        parents.add(card_id)
        if card.get("categoryId",category)!=category or card.get("sourceFile",full_path)!=full_path:
            raise ValueError("Mismatched card source")
        numbers=set()
        for q in card["questions"]:
            number=q["number"]
            if type(number) is not int or number<=0 or number in numbers:
                raise ValueError("Invalid question number")
            numbers.add(number)
            counts["card_questions"]+=1
            key=q.get("sourceQuestionId")
            if not isinstance(key,str) or key not in by_id:
                counts["unresolved"]+=1
                continue
            if key in seen:
                counts["repeated_card_reference"]+=1
            seen.add(key)
            counts["resolved"]+=1
            original=by_id[key]
            if (q.get("targetId",target)!=target or q.get("categoryId",category)!=category
                    or answer_signature(q)!=answer_signature(original)
                    or ("knowledge" in q and clean(q["knowledge"])!=clean(original["knowledge"]))
                    or ("primary_knowledge_unit_id" in q and q["primary_knowledge_unit_id"]!=original["primary_knowledge_unit_id"])):
                counts["conflicting"]+=1
                continue
            counts["matching"]+=1
            if not q.get("knowledge") or not q.get("primary_knowledge_unit_id"):
                counts["missing_card_context"]+=1
    return dict(full_questions=len(full_candidates),cards=len(parents),
                **{k:counts[k] for k in ("card_questions","resolved","matching","unresolved","conflicting",
                    "missing_card_context","repeated_card_reference")},
                unique_full_references=len(seen), training_approved=0,
                duplicate_training_rows_created=0, factual_accuracy_verified=False)
