"""Conservative candidate selection over the verified AHA retrieval index."""
import re
import unicodedata

from role_auto import answer_unmarked
from role_evidence import FORM, parse_question
from role_source import cited_result
from knowledge import tokens

SELECTOR = "exact-action-in-verified-index-v1"

LANGUAGE_SELECTOR = "exact-language-in-verified-index-v1"
LANGUAGE_NAMES = {"engelsk": "en", "tysk": "de", "fransk": "fr", "spansk": "es",
                  "portugisisk": "pt", "svensk": "sv", "dansk": "da",
                  "nynorsk": "nn", "bokmål": "nb", "norsk": "nb",
                  "finsk": "fi", "islandsk": "is", "arabisk": "ar", "hindi": "hi",
                  "persisk": "fa", "urdu": "ur", "russisk": "ru", "kinesisk": "zh",
                  "japansk": "ja", "koreansk": "ko", "nederlandsk": "nl",
                  "gresk": "el", "tyrkisk": "tr", "polsk": "pl", "ukrainsk": "uk",
                  "hazaragi": "haz"}
TERM = r"[^\W\d_]+(?:[ '’-][^\W\d_]+){0,5}"
QUOTED_TERM = rf'(?:«(?P<quoted>{TERM})»|(?P<bare>{TERM}))'
TRANSLATION_QUERY = re.compile(
    rf"(?:hva (?:betyr|heter|er)|hvordan sier man) (?:ordet )?{QUOTED_TERM} på "
    rf"(?P<language>{'|'.join(LANGUAGE_NAMES)})\??", re.IGNORECASE)
DEFINITION_QUERY = re.compile(rf"hva betyr (?:ordet )?{QUOTED_TERM}\??", re.IGNORECASE)
TRANSLATION_ROW = re.compile(
    r"(?P<quote>(?P<term>[^()=]{1,120}) \(nb\) = "
    r"(?P<answer>[^()=]{1,300}?) \((?P<target>[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)\)\.)(?: |$)")
DEFINITION_ROW = re.compile(r"(?P<term>[^()=]{1,120}) \(nb\): (?P<answer>.+)")


def language_query(question):
    if not isinstance(question, str) or len(question) > 2000:
        return None
    q = " ".join(unicodedata.normalize("NFC", question).split())
    for kind, pattern in (("translation", TRANSLATION_QUERY), ("definition", DEFINITION_QUERY)):
        match = pattern.fullmatch(q)
        if match:
            term = (match["quoted"] or match["bare"]).casefold()
            target = LANGUAGE_NAMES[match["language"].casefold()] if kind == "translation" else None
            return kind, term, target
    return None


def language_candidate(row, query):
    kind, term, _ = query
    if row.get("kind") != "language" or row.get("language") != "nb":
        return False
    marker = " (nb) = " if kind == "translation" else " (nb): "
    return row["text"].casefold().startswith(term + marker)


def extract_answer(row, question):
    """Replay only exact normalized language rows or the existing action recognizer."""
    query = language_query(question)
    if query:
        kind, term, target = query
        if not language_candidate(row, query):
            return {"status": "not_in_source"}
        if kind == "translation":
            # A reverse or same-language translation is not implied by a row.
            if target == "nb":
                return {"status": "not_in_source"}
            match = TRANSLATION_ROW.match(row["text"])
            if not match:
                return {"status": "unsupported", "reason": "unrecognized_language_format"}
            if match["target"] != target:
                return {"status": "not_in_source"}
            quote = match["quote"]
        else:
            match = DEFINITION_ROW.fullmatch(row["text"])
            if not match:
                return {"status": "unsupported", "reason": "unrecognized_language_format"}
            quote = row["text"]
        if match["term"].casefold() != term or not match["answer"].strip():
            return {"status": "unsupported", "reason": "unrecognized_language_format"}
        return {"status": "answered", "answer": match["answer"], "quote": quote}
    return answer_unmarked(row["text"], question)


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
    language = language_query(question)
    if language:
        records = [row for row in rows if language_candidate(row, language)]
        # A broad meaning question may be a subject query rather than a
        # dictionary lookup. Only select a definition route if a definition
        # record actually exists. An explicit translation request stays exact.
        if language[0] == "definition" and not records:
            return None
        method = LANGUAGE_SELECTOR
    else:
        parsed = parse_question(question)
        if parsed is None:
            return None
        _,predicate,_ = parsed
        forms = {form for form,canonical in FORM.items() if canonical == predicate}
        records = [row for row in rows if forms & (indexed_terms[row["id"]][1] if indexed_terms is not None else tokens(row["text"]))]
        method = SELECTOR
    answers,ambiguous,unsettled = [],[],[]
    for row in records:
        result = extract_answer(row, question)
        status = result["status"]
        summary = {"record_id":row["id"],"title":row["title"],"status":status}
        if status == "answered":
            answers.append((row,result,summary))
        elif status == "ambiguous":
            ambiguous.append(summary)
        elif status != "not_in_source":
            unsettled.append({**summary,"reason":result.get("reason","unsupported_source")})
    base = {"method":method,"scanned_records":len(rows),"action_candidates":len(records)}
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
