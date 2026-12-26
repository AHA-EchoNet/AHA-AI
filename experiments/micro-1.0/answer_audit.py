"""Check source provenance and response boundaries, not factual truth."""
from knowledge import citations, LOCAL_RETRIEVAL_SCOPE
from role_find import extract_answer, find_grounded, language_query, subject_query, topic_description_query, generic_definition_query, compare_topics, reviewed_question_match, location_question, limit_question, polarity_question, reviewed_polarity_mentions, REVIEWED_REPORT_CONFLICT_SELECTOR, REVIEWED_YEAR_SCOPE_SELECTOR

STATUSES = {"grounded_comparison","grounded_scoped_reports","grounded_conflict","grounded_answer","sources_found","no_relevant_source",
            "ambiguous","needs_review","not_in_source"}


def audit(result, rows, question, corpus_id, mode):
    if (result.get("question") != question or result.get("corpus_id") != corpus_id
            or result.get("corpus_mode") != mode or result.get("status") not in STATUSES):
        raise ValueError("Response context mismatch")
    by_id = {r["id"]:r for r in rows}
    evidence = result["evidence"]
    status = result["status"]
    if not isinstance(evidence,list) or len(evidence)>10:
        raise ValueError("Invalid evidence count")
    seen = set()
    for hit in evidence:
        key = hit["record_id"]
        row = by_id.get(key)
        if row is None or key in seen:
            raise ValueError("Unknown or duplicate source")
        seen.add(key)
        expected = [{"url":e["source"]["url"],"revision":e["source"]["revision"],
                     **({"origin":e["origin"]} if "origin" in e else {})}
                    for e in citations(row)]
        if (hit["title"] != row["title"] or hit["kind"] != row["kind"]
                or hit["citations"] != expected or not expected):
            raise ValueError("Source provenance mismatch")
        quote = hit["quote"]
        if not isinstance(quote,str) or not quote.strip() or quote not in row["text"]:
            raise ValueError("Source excerpt mismatch")
        if status == "sources_found" and quote != row["text"]:
            raise ValueError("Retrieval excerpt changed")
    if "source_polarities" in result and status!="grounded_conflict":
        raise ValueError("Source polarity labels require audited conflict")
    if "source_report_values" in result and status!="grounded_conflict":
        raise ValueError("Source-report labels require audited conflict")
    if "scoped_source_reports" in result and status!="grounded_scoped_reports":
        raise ValueError("Scoped report labels require audited scope separation")
    if "calendar_relations" in result and status!="grounded_scoped_reports":
        raise ValueError("Calendar relations require audited scoped reports")
    if status == "grounded_scoped_reports":
        selected=find_grounded(rows,question)
        if (mode!=LOCAL_RETRIEVAL_SCOPE or not 2<=len(evidence)<=8 or result.get("answer") is not None
                or "experimental_generation" in result or not selected or selected["status"]!="scoped_reports"
                or selected["method"]!=REVIEWED_YEAR_SCOPE_SELECTOR or result.get("grounded")!=selected
                or evidence!=selected["evidence"] or result.get("scoped_source_reports")!=selected["reports"]
                or ("calendar_relations" in result)!=("calendar_relations" in selected)
                or result.get("calendar_relations")!=selected.get("calendar_relations")):
            raise ValueError("Scoped calendar reports mismatch")
        kind="source_scope_comparison"
    elif status == "grounded_conflict":
        selected=find_grounded(rows,question)
        common=(2<=len(evidence)<=8 and result.get("answer") is None
                and "experimental_generation" not in result and selected and selected["status"]=="conflict"
                and result.get("grounded")==selected and evidence==selected["evidence"])
        if not common:
            raise ValueError("Opposed source statements mismatch")
        if selected["method"]==REVIEWED_REPORT_CONFLICT_SELECTOR:
            if (mode!=LOCAL_RETRIEVAL_SCOPE or "source_polarities" in result
                    or result.get("source_report_values")!=selected["reports"]):
                raise ValueError("Reviewed report statements mismatch")
        elif (len(evidence)!=2 or not polarity_question(question) or "source_report_values" in result
                or result.get("source_polarities")!=selected["polarities"]):
            raise ValueError("Opposed source statements mismatch")
        kind="source_conflict"
    elif status == "grounded_comparison":
        selected=compare_topics(rows,question)
        if (len(evidence)!=2 or result["answer"] is not None or "experimental_generation" in result
                or not selected or selected["status"]!="compared" or selected["evidence"]!=evidence):
            raise ValueError("Two-source comparison mismatch")
        kind="source_comparison"
    elif status == "grounded_answer":
        if compare_topics(rows,question) is not None or len(evidence)!=1 or "experimental_generation" in result:
            raise ValueError("Grounded answer requires one source and no draft")
        hit = evidence[0]
        replay = extract_answer(by_id[hit["record_id"]], question)
        if (replay["status"]!="answered" or replay["answer"]!=result["answer"]
                or replay["quote"]!=hit["quote"]):
            raise ValueError("Answer extraction mismatch")
        if (language_query(question) or subject_query(question) or topic_description_query(question)
                or generic_definition_query(question) or location_question(question) or limit_question(question) or polarity_question(question) or any(reviewed_question_match(row,question) or reviewed_polarity_mentions(row,question) for row in rows)):
            # A valid single quote is not enough if another eligible lexical or subject
            # record gives a competing answer. Replay the same full scope.
            selected = find_grounded(rows, question)
            if (not selected or selected["status"] != "answered"
                    or selected["answer"] != result["answer"]
                    or selected["evidence"] != evidence):
                raise ValueError("Grounded answer selection mismatch")
        kind = "source_extraction"
    else:
        if result["answer"] is not None or bool(evidence)!=(status=="sources_found"):
            raise ValueError("Unsupported answer or evidence")
        kind = "source_candidates" if evidence else "abstention"
    if "experimental_generation" in result:
        if mode==LOCAL_RETRIEVAL_SCOPE: raise ValueError("Local retrieval cannot generate model drafts")
        draft = result["experimental_generation"]
        if status!="sources_found" or draft["status"] not in ("unverified","context_too_long"):
            raise ValueError("Invalid draft separation")
        if draft["status"]=="unverified" and (not isinstance(draft.get("text"),str)
                or type(draft.get("valid_utf8")) is not bool):
            raise ValueError("Invalid draft content")
    return dict(format="aha-answer-audit-v1",kind=kind,source_count=len(evidence),
                source_binding_checked=True,extraction_replayed=status in ("grounded_answer","grounded_comparison","grounded_conflict","grounded_scoped_reports"),
                factual_truth_verified=False,model_draft_verified=False,
                synthetic_demo=mode=="demo",
                **({"local_retrieval_only":True} if mode==LOCAL_RETRIEVAL_SCOPE else {}))
