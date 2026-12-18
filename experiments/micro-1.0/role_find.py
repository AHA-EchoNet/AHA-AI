"""Conservative candidate selection over the verified AHA retrieval index."""
from role_auto import answer_unmarked
from role_evidence import FORM, parse_question
from role_source import cited_result
from knowledge import tokens

SELECTOR = "exact-action-in-verified-index-v1"


def topic_terms(topic):
    if topic is None or topic == "":
        return set()
    if not isinstance(topic,str) or len(topic)>160 or not (terms := tokens(topic)):
        raise ValueError("Use up to 160 characters from the source title")
    return terms


def scope_rows(rows, topic, *, indexed_terms=None):
    terms = topic_terms(topic)
    return [row for row in rows if terms <= (indexed_terms[row["id"]][0] if indexed_terms is not None else tokens(row["title"]))] if terms else rows


def find_grounded(rows, question, *, indexed_terms=None):
    # The caller has verified the whole index and applied any explicit scope.
    # Do not truncate the candidate set to the first ranked excerpts.
    parsed = parse_question(question)
    if parsed is None:
        return None
    _,predicate,_ = parsed
    forms = {form for form,canonical in FORM.items() if canonical == predicate}
    records = [row for row in rows if forms & (indexed_terms[row["id"]][1] if indexed_terms is not None else tokens(row["text"]))]
    answers,ambiguous,unsettled = [],[],[]
    for row in records:
        result = answer_unmarked(row["text"],question)
        status = result["status"]
        summary = {"record_id":row["id"],"title":row["title"],"status":status}
        if status == "answered":
            answers.append((row,result,summary))
        elif status == "ambiguous":
            ambiguous.append(summary)
        elif status != "not_in_source":
            unsettled.append({**summary,"reason":result.get("reason","unsupported_source")})
    base = {"method":SELECTOR,"scanned_records":len(rows),"action_candidates":len(records)}
    candidates = [s for _,_,s in answers] + ambiguous + unsettled
    preview = sorted(candidates,key=lambda s:s["record_id"])[:8]
    if len(answers)>1 or ambiguous:
        return {**base,"status":"ambiguous","candidates":preview}
    if unsettled:
        return {**base,"status":"needs_review","candidates":preview}
    if not answers:
        return {**base,"status":"not_in_source","candidates":[]}
    row,result,_ = answers[0]
    evidence = cited_result(row,result,{"record_id":row["id"],"kind":row["kind"]})
    return {**base,"status":"answered","answer":result["answer"],
            "evidence":[{"record_id":evidence["record_id"],"title":evidence["title"],
                         "kind":evidence["kind"],"quote":evidence["quote"],
                         "citations":evidence["citations"]}]}
