"""Conservative candidate selection over the verified AHA retrieval index."""
import re
import unicodedata

from role_auto import answer_unmarked
from role_evidence import FORM, parse_question, location_question, location_mentions, location_answer, polarity_question, polarity_mentions, polarity_answer
from role_source import cited_result
from knowledge import citations, tokens, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH, reviewed_paragraph_text, reviewed_limit_text, reviewed_polarity_entries, reviewed_direct_prefix, reviewed_source_report, reviewed_calendar_bounds, CALENDAR_REPORT_KINDS

SELECTOR = "exact-action-in-verified-index-v1"
LOCATION_SELECTOR = "explicit-source-location-binding-v1"
POLARITY_SELECTOR = "explicit-source-polarity-binding-v1"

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
# Dictionary headwords may be long phrases with internal punctuation. Match
# the complete explicitly requested headword, never infer missing words.
EXACT_TERM = r'(?:«(?P<quoted>[^«»<>\n]{1,120})»|(?P<bare>[^«»<>\n]{1,120}?))'
DEFINITION_QUERY = re.compile(
    rf"(?:hva betyr (?:(?:ordet|uttrykket|ordtaket) )?|hva er (?:ordet|uttrykket|ordtaket) ){EXACT_TERM}\??",
    re.IGNORECASE)
GENERIC_DEFINITION_QUERY = re.compile(rf"hva er (?:begrepet )?{EXACT_TERM}\??", re.IGNORECASE)
TRANSLATION_ROW = re.compile(
    r"(?P<quote>(?P<term>[^()=]{1,120}) \(nb\) = "
    r"(?P<answer>[^()=]{1,300}?) \((?P<target>[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)\)\.)(?: |$)")
DEFINITION_MARKER = " (nb): "


def language_query(question):
    if not isinstance(question, str) or len(question) > 2000:
        return None
    q = " ".join(unicodedata.normalize("NFC", question).split())
    for kind, pattern in (("translation", TRANSLATION_QUERY), ("definition", DEFINITION_QUERY)):
        match = pattern.fullmatch(q)
        if match:
            term = (match["quoted"] or match["bare"]).strip().casefold()
            target = LANGUAGE_NAMES[match["language"].casefold()] if kind == "translation" else None
            return kind, term, target
    return None


def generic_definition_query(question):
    """Fallback only: an exact dictionary definition if no exact subject exists."""
    if not isinstance(question,str) or len(question)>2000:
        return None
    q=" ".join(unicodedata.normalize("NFC",question).split())
    match=GENERIC_DEFINITION_QUERY.fullmatch(q)
    if not match:
        return None
    term=(match["quoted"] or match["bare"]).strip().casefold()
    # The existing dialogue owns bare pronoun follow-up questions.
    if term in {"det","den","dette","de","disse","temaet","emnet"}:
        return None
    return ("definition",term,None)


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

TOPIC_DESCRIPTION_SELECTOR = "exact-topic-description-in-verified-index-v1"
TOPIC_DESCRIPTION_QUERY = re.compile(
    rf"(?:hva er|forklar|kan du forklare|fortell om|kan du fortelle om|hva vet vi om) (?:begrepet )?{EXACT_TERM}\??",
    re.IGNORECASE)
TOPIC_DESCRIPTION_KINDS = {"subject", "writing"}
TOPIC_PRONOUNS = {"det", "den", "dette", "de", "disse", "dette emnet", "temaet", "emnet"}
DESCRIPTION_ATTRIBUTION=re.compile(
    r"^(?:hypotesen er at|antakelsen er at|det er uklart om|ifølge)\b|"
    r"\b(?:hevder|påstår|avviser|benekter) at\b",re.IGNORECASE)


def topic_description_query(question):
    """Explicit request for one exact titled descriptive source, not free synthesis."""
    if not isinstance(question, str) or len(question) > 2000:
        return None
    q = " ".join(unicodedata.normalize("NFC", question).split())
    match = TOPIC_DESCRIPTION_QUERY.fullmatch(q)
    if not match:
        # A long or punctuated literal title can still be requested as a
        # direct "Hva er ...?" question. Keep subject priority when it exists.
        generic=generic_definition_query(question)
        return generic[1] if generic and generic[1] not in TOPIC_PRONOUNS else None
    term = (match["quoted"] or match["bare"]).strip().casefold()
    return term if term not in TOPIC_PRONOUNS else None


def topic_description_candidate(row, term):
    return (row.get("kind") in TOPIC_DESCRIPTION_KINDS and row.get("language")=="nb"
            and isinstance(row.get("title"),str)
            and unicodedata.normalize("NFC",row["title"]).casefold()==term)


def reviewed_concept_definition(row):
    """Bound to an explicit concept record in all existing verified citations.

    No inference from a title, raw candidate tag, or mixed source provenance.
    The normalizer preserves the type only on reviewed subject records.
    """
    if row.get("kind") != "subject":
        return False
    refs = citations(row)
    if not refs:
        return False
    for ref in refs:
        origin = ref.get("origin", {})
        key = origin.get("record_key", "")
        if (origin.get("trace_type") != "concept_definition" or
                not isinstance(key,str) or not key.startswith("concept:") or not key[8:] or
                origin.get("claim_ids") != []):
            return False
    return True


def reviewed_local_editorial_anchor(row):
    """Allow explicit claim-bound editorial notes as well as concept notes.

    Only the local-only reviewed question/paragraph callers may use this
    gate. A claim-supported record does not become a concept definition.
    Every source binding must identify the same registered fact scope.
    """
    if reviewed_concept_definition(row):
        return True
    refs = citations(row)
    fact_ids = row.get("canonical_fact_ids", [])
    if not refs or not isinstance(fact_ids, list) or not fact_ids:
        return False
    anchors = set()
    for ref in refs:
        origin = ref.get("origin", {})
        key = origin.get("record_key")
        note = origin.get("local_editorial_summary")
        claims = origin.get("claim_ids")
        if (origin.get("trace_type") != "claim_supported"
                or not isinstance(key, str) or not key.strip() or key.startswith("concept:")
                or not isinstance(note, dict)
                or note.get("note_type") != "original_editorial_summary"
                or note.get("reviewed_paragraph") is not True
                or not isinstance(note.get("source_locator"), str)
                or not note["source_locator"].strip()
                or not isinstance(claims, list)):
            return False
        anchor = note.get("source_claim_reference")
        if not isinstance(anchor, str) or anchor not in fact_ids or anchor not in claims:
            return False
        anchors.add(anchor)
    return len(anchors) == 1


REVIEWED_QUESTION_SELECTOR = "exact-reviewed-local-question-v1"

def reviewed_question_key(question):
    if not isinstance(question,str) or not 12<=len(question)<=200:
        return None
    return " ".join(unicodedata.normalize("NFC",question).split()).casefold().removesuffix("?")

def reviewed_question_match(row,question):
    """An explicit source-reviewed question, not an inferred synonym or broad match."""
    auth=row.get("authorization")
    if (row.get("kind")!="subject" or row.get("language")!="nb"
            or row.get("use_scope")!=LOCAL_RETRIEVAL_SCOPE
            or not isinstance(auth,dict) or set(auth)!=set(LOCAL_RETRIEVAL_AUTH)
            or any(auth.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items())
            or not reviewed_local_editorial_anchor(row)):
        return False
    key=reviewed_question_key(question)
    if not key:
        return False
    refs=citations(row)
    # Every provenance binding must independently license exactly this phrasing.
    return bool(refs) and all(
        c.get("origin",{}).get("local_editorial_summary",{}).get("note_type")=="original_editorial_summary"
        and c.get("origin",{}).get("local_editorial_summary",{}).get("source_claim_reference") in row.get("canonical_fact_ids",[])
        and isinstance(c.get("origin",{}).get("local_editorial_summary",{}).get("reviewed_questions"),list)
        and key in {reviewed_question_key(q) for q in c["origin"]["local_editorial_summary"]["reviewed_questions"]}
        for c in refs
    )

def reviewed_local_paragraph(row):
    auth=row.get("authorization")
    if (row.get("kind")!="subject" or row.get("language")!="nb"
            or row.get("use_scope")!=LOCAL_RETRIEVAL_SCOPE
            or not isinstance(auth,dict) or set(auth)!=set(LOCAL_RETRIEVAL_AUTH)
            or any(auth.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items())
            or not reviewed_local_editorial_anchor(row)):
        return False
    refs=citations(row)
    return bool(refs) and all(
        c.get("origin",{}).get("local_editorial_summary",{}).get("note_type")=="original_editorial_summary"
        and c.get("origin",{}).get("local_editorial_summary",{}).get("source_claim_reference") in row.get("canonical_fact_ids",[])
        and c.get("origin",{}).get("local_editorial_summary",{}).get("reviewed_paragraph") is True
        and isinstance(c.get("origin",{}).get("local_editorial_summary",{}).get("reviewed_questions"),list)
        and bool(c["origin"]["local_editorial_summary"]["reviewed_questions"])
        for c in refs)


def reviewed_direct_answer(row,question):
    """A locally reviewed question may separate a direct answer from the
    exact limitation, but only if every provenance reference agrees. Never
    select an arbitrary sentence or remove a substantive qualifier.
    """
    key=reviewed_question_key(question)
    refs=citations(row)
    notes=[c.get("origin",{}).get("local_editorial_summary",{}) for c in refs]
    def mentions(note):
        choices=note.get("reviewed_direct_questions",[])
        return isinstance(choices,list) and any(reviewed_question_key(q)==key for q in choices)
    if not any(mentions(note) for note in notes):
        return None
    if not reviewed_local_paragraph(row) or not all(mentions(n) for n in notes):
        return {"status":"unsupported","reason":"reviewed_direct_citations_disagree"}
    try:
        prefixes=[reviewed_direct_prefix(row["text"],note.get("reviewed_limit"),
                    note.get("reviewed_direct_questions"),note.get("reviewed_questions")) for note in notes]
    except ValueError:
        return {"status":"unsupported","reason":"reviewed_direct_requires_complete_source"}
    if len(set(prefixes))!=1:
        return {"status":"unsupported","reason":"reviewed_direct_citations_disagree"}
    return {"status":"answered","answer":prefixes[0],"quote":row["text"]}


REVIEWED_REPORT_CONFLICT_SELECTOR = "exact-reviewed-source-report-conflict-v1"
REVIEWED_YEAR_SCOPE_SELECTOR = "exact-reviewed-calendar-year-scope-v1"

def _reviewed_report_binding(row, question, result):
    """Return explicit same-scope source-report metadata, never infer it from
    arbitrary numbers or topic similarity. All citations must agree.
    """
    if not reviewed_local_paragraph(row) or not reviewed_question_match(row,question):
        return None
    key=reviewed_question_key(question);bindings=[];urls=set()
    for ref in citations(row):
        note=ref.get("origin",{}).get("local_editorial_summary",{})
        try:
            report=reviewed_source_report(row["text"],note)
            direct=reviewed_direct_prefix(row["text"],note.get("reviewed_limit"),
                    note.get("reviewed_direct_questions"),note.get("reviewed_questions"))
        except ValueError:
            return None
        if (key not in {reviewed_question_key(q) for q in note["reviewed_direct_questions"]}
                or result["answer"]!=direct
                or note["source_claim_reference"] not in row.get("canonical_fact_ids",[])):
            return None
        bindings.append({**report,"target_fact_id":note["source_claim_reference"]})
        urls.add(ref["source"]["url"])
    if not bindings or any(x!=bindings[0] for x in bindings):
        return None
    b=bindings[0]
    kind=b.get("kind")
    if kind=="named_attribution":
        value=" og ".join(sorted(n.casefold() for n in b["value_text"].split(" og ")))
    elif kind in CALENDAR_REPORT_KINDS - {"calendar_year"}:
        lower,upper=reviewed_calendar_bounds(b)
        value={"start_year":lower,"end_year":upper}
    else:
        value=int(b["value_text"].replace(" ",""))
    return {"record_id":row["id"],"scope":b["scope"],"unit":b["unit"],
            "value_text":b["value_text"],"value":value,
            "target_fact_id":b["target_fact_id"],"answer":result["answer"],
            **({"kind":b["kind"]} if "kind" in b else {})},urls


def reviewed_calendar_relations(reports):
    """Compare calendar bounds only within the same explicit event scope."""
    result=[]
    for i,left in enumerate(reports):
        for right in reports[i+1:]:
            same=left["scope"]==right["scope"]
            a,b=reviewed_calendar_bounds(left)
            c,d=reviewed_calendar_bounds(right)
            relation=("overlap" if max(a,c)<=min(b,d) else "non_overlap") if same else "scope_not_comparable"
            result.append({"left_record_id":left["record_id"],"right_record_id":right["record_id"],
                           "same_registered_scope":same,"relation":relation,
                           "truth_verified":False,"canonical_write":False})
    return result


def calendar_relation_message(relations):
    """Describe the bound comparison; never explain or adjudicate the sources."""
    parts=[]
    if any(r["relation"]=="scope_not_comparable" for r in relations):
        parts.append("Minst ett kildepar har ulik registrert hendelsesavgrensning. Det kan ikke sammenlignes som samme hendelse.")
    if any(r["relation"]=="overlap" for r in relations):
        parts.append("Minst ett kildepar har overlappende tidsangivelser for samme registrerte hendelsesavgrensning. Det er forenlig på kalendernivå, men ikke uavhengig bekreftelse.")
    if any(r["relation"]=="non_overlap" for r in relations):
        parts.append("Minst ett kildepar oppgir ikke-overlappende tidsangivelser for samme registrerte hendelsesavgrensning. Det er et avvik mellom kildeutsagnene, ikke bevis for hvilket utsagn som er riktig eller hvorfor de avviker.")
    return " ".join(parts)


REVIEWED_POLARITY_SELECTOR = "exact-reviewed-local-polarity-v1"

def reviewed_polarity_mentions(row, question):
    """Candidate detection includes partly annotated/competing provenance."""
    key=reviewed_question_key(question)
    if key is None:
        return False
    for ref in citations(row):
        note=ref.get("origin",{}).get("local_editorial_summary",{})
        entries=note.get("reviewed_polarities",[])
        if isinstance(entries,list) and any(isinstance(x,dict) and
                reviewed_question_key(x.get("question"))==key for x in entries):
            return True
    return False

def reviewed_polarity_answer(row, question):
    if not reviewed_polarity_mentions(row,question):
        return {"status":"not_in_source"}
    if not reviewed_local_paragraph(row) or not reviewed_paragraph_text(row["text"]):
        return {"status":"unsupported","reason":"reviewed_polarity_requires_local_review"}
    key=reviewed_question_key(question); matches=[]
    for ref in citations(row):
        local=ref["origin"]["local_editorial_summary"]
        try:
            entries=reviewed_polarity_entries(row["text"],local.get("reviewed_polarities"),local["reviewed_questions"])
        except ValueError:
            return {"status":"unsupported","reason":"reviewed_polarity_citations_disagree"}
        selected=[(x["answer"],x["span"]) for x in entries if reviewed_question_key(x["question"])==key]
        if len(selected)!=1:
            return {"status":"unsupported","reason":"reviewed_polarity_citations_disagree"}
        matches.extend(selected)
    if not matches or len(set(matches))!=1:
        return {"status":"unsupported","reason":"reviewed_polarity_citations_disagree"}
    label,span=matches[0]
    # The complete source paragraph remains evidence and is replayed on
    # follow-up. The answer is just an editor-registered label and span.
    return {"status":"answered","answer":label+" "+span,"quote":row["text"]}

LIMIT_SELECTOR = "exact-reviewed-source-limit-v1"
LIMIT_QUERY = re.compile(
    rf"(?:hva er begrensningen ved|hva er begrensningene ved|hva kan vi ikke slutte av) {EXACT_TERM}\??",
    re.IGNORECASE)


def limit_question(question):
    if not isinstance(question,str) or len(question)>2000:
        return None
    value=" ".join(unicodedata.normalize("NFC",question).split())
    match=LIMIT_QUERY.fullmatch(value)
    if not match:
        return None
    term=(match["quoted"] or match["bare"]).strip().casefold()
    return term if term and term not in TOPIC_PRONOUNS else None


def reviewed_limit_answer(row, term):
    if not topic_description_candidate(row,term):
        return {"status":"not_in_source"}
    if not reviewed_local_paragraph(row):
        return {"status":"unsupported","reason":"limit_requires_explicit_local_review"}
    quote=row["text"]
    if not reviewed_paragraph_text(quote) or DESCRIPTION_ATTRIBUTION.search(quote):
        return {"status":"unsupported","reason":"limit_requires_explicit_local_review"}
    # Every source reference must bind exactly the same editor-reviewed
    # suffix; no heuristics based on negation or the last sentence alone.
    limits=[c.get("origin",{}).get("local_editorial_summary",{}).get("reviewed_limit") for c in citations(row)]
    if not limits or not all(reviewed_limit_text(quote,x) for x in limits) or len(set(limits))!=1:
        return {"status":"unsupported","reason":"limit_requires_explicit_local_review"}
    return {"status":"answered","answer":limits[0],"quote":quote}


def topic_description_answer(row, term):
    if not topic_description_candidate(row,term):
        return {"status":"not_in_source"}
    quote=row["text"]
    if reviewed_local_paragraph(row):
        if not reviewed_paragraph_text(quote) or DESCRIPTION_ATTRIBUTION.search(quote):
            return {"status":"unsupported","reason":"topic_description_requires_review"}
        # Preserve the complete scoped explanation, including its limitations.
        return {"status":"answered","answer":quote,"quote":quote}
    if not isinstance(quote,str) or not 8<=len(quote)<=600 or DESCRIPTION_ATTRIBUTION.search(quote):
        return {"status":"unsupported","reason":"topic_description_requires_review"}
    if reviewed_concept_definition(row):
        # An explicitly reviewed definition is quoted in full. Negation,
        # enumerations and scope qualifiers are retained, never projected
        # into a simpler unqualified claim or mechanism.
        if not re.fullmatch(r"[^.!?;<>\n]+\.",quote):
            return {"status":"unsupported","reason":"topic_description_requires_review"}
    elif not SENTENCE.fullmatch(quote) or QUALIFIER.search(quote) or "," in quote:
        return {"status":"unsupported","reason":"topic_description_requires_review"}
    # This is exactly one source's explicit description. We do not assert that
    # it is complete, a formal definition, or independently verified truth.
    return {"status":"answered","answer":quote,"quote":quote}


def mechanism_question_from_topic(title,quote):
    """Project an exact explicit mechanism sentence into the existing question grammar.

    No causal inference: the effect named in the source must be the exact topic,
    and subject_answer will still replay the complete relation on verified retrieval.
    """
    if not isinstance(title,str) or not isinstance(quote,str) or not SENTENCE.fullmatch(quote):
        return None
    if QUALIFIER.search(quote) or DESCRIPTION_ATTRIBUTION.search(quote) or "," in quote:
        return None
    match=re.fullmatch(rf"(?P<actor>{TERM}) bidrar til (?P<effect>{re.escape(title)}) gjennom .+\.",
                       quote,re.IGNORECASE)
    if not match:
        return None
    query=f"Hvordan bidrar {match['actor']} til {match['effect']}?"
    return query if subject_query(query) else None


def location_candidate(row, query):
    return (row.get("kind") in ("subject","writing","place") and row.get("language")=="nb"
            and location_mentions(row.get("text"),query[1]))


def polarity_candidate(row, query):
    return row.get("kind") in ("subject","writing","place") and row.get("language")=="nb" and polarity_mentions(row.get("text"),query)


def extract_answer(row, question):
    """Replay bounded language, subject, exact-topic and existing action extraction."""
    if reviewed_polarity_mentions(row,question):
        return reviewed_polarity_answer(row,question)
    if (polarity:=polarity_question(question)) is not None:
        return polarity_answer(row["text"],question) if polarity_candidate(row,polarity) else {"status":"not_in_source"}
    limit=limit_question(question)
    if limit is not None:
        return reviewed_limit_answer(row,limit)
    if reviewed_question_match(row,question):
        direct=reviewed_direct_answer(row,question)
        if direct is not None:
            return direct
        return topic_description_answer(row,unicodedata.normalize("NFC",row["title"]).casefold())
    query = language_query(question)
    if not query and row.get("kind")=="language":
        query=generic_definition_query(question)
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
            original, marker, answer = row["text"].partition(DEFINITION_MARKER)
            if not marker or original.casefold()!=term or not answer.strip():
                return {"status":"unsupported","reason":"unrecognized_language_format"}
            return {"status":"answered","answer":answer,"quote":row["text"]}
        if match["term"].casefold() != term or not match["answer"].strip():
            return {"status": "unsupported", "reason": "unrecognized_language_format"}
        return {"status": "answered", "answer": match["answer"], "quote": quote}
    subject = subject_query(question)
    if subject:
        return subject_answer(row, subject)
    if (location:=location_question(question)) is not None:
        return location_answer(row["text"],question) if location_candidate(row,location) else {"status":"not_in_source"}
    description=topic_description_query(question)
    if description:
        return topic_description_answer(row,description)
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


COMPARISON_SELECTOR = "two-exact-topic-descriptions-v1"
COMPARISON_PREFIXES = ("hva er forskjellen mellom", "hva er forskjellen på", "sammenlign")
COMPARISON_START = re.compile(r"^(?:" + "|".join(COMPARISON_PREFIXES) + r")(?:\s|[?]|$)", re.IGNORECASE)
COMPARISON_PAIR = re.compile(r'(?:«([^«»<>?\n]{1,120})»|([^«»<>?\n]{1,120}?)) og (?:«([^«»<>?\n]{1,120})»|([^«»<>?\n]{1,120}?))\??', re.IGNORECASE)


def comparison_query(question):
    """Return two literal titles; empty tuple means an unclear comparison.

    Unquoted conjunctions in the arguments are ambiguous, so request quotes.
    No guessing at a missing side or extrapolating a relation from overlap.
    """
    if not isinstance(question,str) or len(question)>2000:
        return None
    q=" ".join(unicodedata.normalize("NFC",question).split())
    start=COMPARISON_START.match(q)
    if not start:
        return None
    pair=COMPARISON_PAIR.fullmatch(q[start.end():].strip())
    if not pair:
        return ()
    a,b=(pair[1] or pair[2]).strip().casefold(),(pair[3] or pair[4]).strip().casefold()
    if (not a or not b or a==b or a in TOPIC_PRONOUNS or b in TOPIC_PRONOUNS
            or (pair[2] and " og " in a) or (pair[4] and " og " in b)):
        return ()
    return a,b


def compare_topics(rows, question, *, indexed_terms=None):
    pair=comparison_query(question)
    if pair is None:
        return None
    if not pair:
        return {"status":"needs_review"}
    sides=[]
    for term in pair:
        selected=find_grounded(rows, f"Forklar «{term}»", indexed_terms=indexed_terms)
        if not selected or selected["status"]!="answered":
            return {"status":selected["status"] if selected else "not_in_source"}
        hit,=selected["evidence"]
        if (selected["method"]!=TOPIC_DESCRIPTION_SELECTOR or hit["kind"]!="subject"
                or unicodedata.normalize("NFC",hit["title"]).casefold()!=term
                or selected["answer"]!=hit["quote"]):
            return {"status":"needs_review"}
        sides.append(hit)
    if sides[0]["record_id"]==sides[1]["record_id"]:
        return {"status":"needs_review"}
    return {"status":"compared", "evidence":sides}


def _exact_evidence_hit(row,result):
    hit=cited_result(row,result,{"record_id":row["id"],"kind":row["kind"]})
    return {"record_id":hit["record_id"],"title":hit["title"],"kind":hit["kind"],"quote":hit["quote"],"citations":hit["citations"]}


def find_grounded(rows, question, *, indexed_terms=None):
    # The caller has verified the whole index and applied any explicit scope.
    # Do not truncate the candidate set to the first ranked excerpts.
    language = language_query(question)
    reviewed=[row for row in rows if reviewed_question_match(row,question)]
    annotated=[row for row in rows if reviewed_polarity_mentions(row,question)]
    if annotated:
        titles={unicodedata.normalize("NFC",r["title"]).casefold() for r in annotated}
        polarity=polarity_question(question)
        records=[r for r in rows if r in annotated or r in reviewed
                 or (r.get("kind")=="subject" and unicodedata.normalize("NFC",r["title"]).casefold() in titles)
                 or (polarity and polarity_candidate(r,polarity))]
        method=REVIEWED_POLARITY_SELECTOR
    elif (polarity:=polarity_question(question)) is not None:
        records=[r for r in rows if polarity_candidate(r,polarity)]
        method=POLARITY_SELECTOR
    elif (limit:=limit_question(question)) is not None:
        records=[row for row in rows if topic_description_candidate(row,limit)]
        method=LIMIT_SELECTOR
    elif reviewed:
        # Detect title collisions too. A competing subject must not be silently ignored.
        desc=topic_description_query(question)
        records=[row for row in rows if reviewed_question_match(row,question)
                 or (desc and topic_description_candidate(row,desc))]
        method=REVIEWED_QUESTION_SELECTOR
    elif language:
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
    elif (location:=location_question(question)) is not None:
        records=[row for row in rows if location_candidate(row,location)]
        method=LOCATION_SELECTOR
    elif (description := topic_description_query(question)) or generic_definition_query(question):
        records=[row for row in rows if description and topic_description_candidate(row,description)]
        if records:
            # Subject descriptions take priority for an unqualified factual query.
            # A conflicting or unsupported subject must not be hidden by a dictionary fallback.
            method=TOPIC_DESCRIPTION_SELECTOR
        else:
            definition=generic_definition_query(question)
            records=[row for row in rows if definition and language_candidate(row,definition)]
            if not records:
                return None  # keep existing candidate retrieval for other titles/kinds
            method=LANGUAGE_SELECTOR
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
        if method==REVIEWED_POLARITY_SELECTOR and result["status"]=="not_in_source":
            result={"status":"unsupported","reason":"competing_local_polarity_record"}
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
    # Two opposite explicit answers to the same scoped question can be
    # displayed as recorded disagreement. Their real-world scopes and
    # independence are not established. Do not adjudicate or generalize.
    if method==REVIEWED_QUESTION_SELECTOR and 2<=len(answers)<=8 and not ambiguous and not unsettled:
        ordered=sorted(answers,key=lambda a:a[0]["id"])
        bindings=[_reviewed_report_binding(row,question,res) for row,res,_ in ordered]
        if all(x is not None for x in bindings):
            reports=[x[0] for x in bindings]
            used_urls=set(); distinct_documents=True
            for report,urls in bindings:
                if not urls or not used_urls.isdisjoint(urls):
                    distinct_documents=False
                    break
                used_urls.update(urls)
            common_target=(distinct_documents and len({x["target_fact_id"] for x in reports})==1
                           and len({row["group_id"] for row,_,_ in ordered})==1)
            if (common_target and all(x.get("kind") in CALENDAR_REPORT_KINDS for x in reports)
                    and any(x.get("kind")!="calendar_year" for x in reports)):
                # Intervals are compared as inclusive calendar bounds, never
                # as counts, and explicitly different event scopes stay apart.
                return {**base,"method":REVIEWED_YEAR_SCOPE_SELECTOR,"status":"scoped_reports",
                        "answer":None,"evidence":[_exact_evidence_hit(row,res) for row,res,_ in ordered],
                        "reports":reports,"calendar_relations":reviewed_calendar_relations(reports)}
            if (common_target and all(x.get("kind")=="calendar_year" for x in reports)
                    and len({x["scope"] for x in reports})>=2):
                # Same historical topic, different expressly registered event
                # scopes. A different calendar label is NOT itself a conflict.
                return {**base,"method":REVIEWED_YEAR_SCOPE_SELECTOR,"status":"scoped_reports",
                        "answer":None,"evidence":[_exact_evidence_hit(row,res) for row,res,_ in ordered],
                        "reports":reports}
            named_attributions=all(x.get("kind")=="named_attribution" for x in reports)
            name_sets=[set(x["value"].split(" og ")) for x in reports] if named_attributions else []
            nonoverlapping=all(left==right or left.isdisjoint(right)
                    for i,left in enumerate(name_sets) for right in name_sets[i+1:])
            if (common_target and (all("kind" not in x for x in reports) or (named_attributions and nonoverlapping))
                    and len({x["scope"] for x in reports})==1 and len({x["unit"] for x in reports})==1
                    and len({x["value"] for x in reports})>=2
                    and len({row["group_id"] for row,_,_ in ordered})==1):
                return {**base,"method":REVIEWED_REPORT_CONFLICT_SELECTOR,"status":"conflict",
                        "answer":None,"evidence":[_exact_evidence_hit(row,res) for row,res,_ in ordered],
                        "reports":reports}
    if (method==POLARITY_SELECTOR and len(answers)==2 and not ambiguous and not unsettled
            and {result["answer"] for _,result,_ in answers}=={"Ja.","Nei."}):
        ordered=sorted(answers,key=lambda a:0 if a[1]["answer"]=="Ja." else 1)
        hits=[_exact_evidence_hit(row,res) for row,res,_ in ordered]
        labels=[{"record_id":row["id"],"answer":res["answer"]} for row,res,_ in ordered]
        return {**base,"status":"conflict","answer":None,"evidence":hits,"polarities":labels}
    if len(answers)>1 or ambiguous:
        return {**base,"status":"ambiguous","candidates":preview}
    if unsettled:
        return {**base,"status":"needs_review","candidates":preview}
    if not answers:
        return {**base,"status":"not_in_source","candidates":[]}
    row,result,_ = answers[0]
    return {**base,"status":"answered","answer":result["answer"],"evidence":[_exact_evidence_hit(row,result)]}
