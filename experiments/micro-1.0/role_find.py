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


# Explicit relations in subject records, not a general reasoning grammar.
# Preserve the entire purpose/mechanism, including its qualifying words.
SUBJECT_SELECTOR = "exact-subject-relation-in-verified-index-v1"
PURPOSE_QUERY = re.compile(rf"hva bruker (?P<arguments>{TERM}) til\??", re.IGNORECASE)
INSTRUMENT_QUERY = re.compile(rf"hva bruker (?P<actor>{TERM}) til å (?P<purpose>{TERM}(?: {TERM})?)\??",
                              re.IGNORECASE)
MECHANISM_QUERY = re.compile(rf"hvordan bidrar (?P<actor>{TERM}) til (?P<effect>{TERM})\??",
                             re.IGNORECASE)
# Reject multiple or subordinate clauses rather than assuming that a fragment
# applies generally. A source must be a complete affirmative sentence.
SENTENCE = re.compile(r"[^.!?;:\n]+\.")
QUALIFIER = re.compile(r"\b(?:ikke|aldri|neppe|kanskje|muligens|visstnok|dersom|hvis|"
                       r"med mindre|i stedet for|men|selv om|uten at)\b", re.IGNORECASE)


def subject_query(question):
    if not isinstance(question, str) or len(question) > 2000:
        return None
    q = " ".join(unicodedata.normalize("NFC", question).split())
    m = INSTRUMENT_QUERY.fullmatch(q)
    if m and not QUALIFIER.search(m["actor"] + " " + m["purpose"]):
        actor, purpose = m["actor"].casefold(), m["purpose"].casefold()
        return ("instrument", (actor + " bruker ", " til å " + purpose + "."),
                tokens(actor + " bruker til å " + purpose))
    m = PURPOSE_QUERY.fullmatch(q)
    if m:
        words = m["arguments"].casefold().split()
        if len(words) >= 2 and not QUALIFIER.search(m["arguments"]):
            prefixes = tuple(" ".join(words[:i]) + " bruker " + " ".join(words[i:])
                             + " til " for i in range(1, len(words)))
            return ("purpose", prefixes, set(words) | {"bruker", "til"})
    m = MECHANISM_QUERY.fullmatch(q)
    if m and not QUALIFIER.search(m["actor"] + " " + m["effect"]):
        actor, effect = m["actor"].casefold(), m["effect"].casefold()
        return ("mechanism", (actor + " bidrar til " + effect + " gjennom ",),
                tokens(actor + " bidrar til " + effect))
    return None


def subject_candidate(row, query, indexed_terms=None):
    if row.get("kind") != "subject" or row.get("language") != "nb":
        return False
    terms = indexed_terms[row["id"]][1] if indexed_terms is not None else tokens(row["text"])
    return query[2] <= terms


def subject_answer(row, query):
    if not subject_candidate(row, query):
        return {"status": "not_in_source"}
    kind, prefixes, _ = query
    quote = row["text"]
    if not SENTENCE.fullmatch(quote) or QUALIFIER.search(quote) or "," in quote:
        return {"status": "unsupported", "reason": "subject_relation_requires_review"}
    if kind == "instrument":
        start, end = prefixes
        if (quote[:len(start)].casefold() != start
                or quote[-len(end):].casefold() != end):
            return {"status": "unsupported", "reason": "subject_relation_requires_review"}
        instrument = quote[len(start):-len(end)]
        if not re.fullmatch(r"[^\W\d_]+(?:-[^\W\d_]+)*", instrument):
            return {"status": "unsupported", "reason": "subject_relation_requires_review"}
        return {"status": "answered", "answer": instrument[0].upper() + instrument[1:] + ".",
                "quote": quote}
    matching = [prefix for prefix in prefixes if quote.casefold().startswith(prefix)]
    if len(matching) != 1:
        return {"status": "unsupported", "reason": "subject_relation_requires_review"}
    # Slice the original source at its literal relation marker. Do not expand,
    # rewrite or infer the answer. Capitalization is display-only.
    prefix = matching[0]
    if quote[:len(prefix)].casefold() != prefix:
        return {"status": "unsupported", "reason": "subject_relation_requires_review"}
    tail = quote[len(prefix):]
    if kind == "purpose" and not tail.startswith("å "):
        return {"status": "unsupported", "reason": "subject_relation_requires_review"}
    if not tail[:-1].strip() or not tail[0].isalpha():
        return {"status": "unsupported", "reason": "subject_relation_requires_review"}
    answer = ("Til " if kind == "purpose" else "Gjennom ") + tail
    return {"status": "answered", "answer": answer, "quote": quote}

def extract_answer(row, question):
    """Replay bounded language, subject and existing action extraction."""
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
    subject = subject_query(question)
    if subject:
        return subject_answer(row, subject)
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
    elif (subject := subject_query(question)):
        records = [row for row in rows if subject_candidate(row, subject, indexed_terms)]
        method = SUBJECT_SELECTOR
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
