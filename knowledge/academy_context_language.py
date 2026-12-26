"""Contextual reading worksheet: questions, not verified historical glosses."""
from collections import Counter
from pilot_language_profile import WORD
from pilot_quality_audit import digest
from pilot_rights_registry import fingerprint
from academy_historical_language import prepare as spelling_prepare

FORMAT = "aha-historical-context-study-v1"

# Authored review questions, not dictionary entries or claims about any passage.
QUESTIONS = {
    "mig": ("reference", "Hvem viser pronomenet til, og hvilken rolle har det?"),
    "dig": ("reference", "Hvem tiltales, og hvem utfører handlingen?"),
    "sig": ("reference", "Hvilket subjekt viser pronomenet tilbake til?"),
    "efter": ("relation", "Er forholdet tidslig, romlig eller knyttet til en handling?"),
    "ogsaa": ("discourse", "Hvilket tidligere utsagn eller ledd utvides?"),
    "hvad": ("grammar", "Er ordet spørrende eller del av en annen grammatisk konstruksjon?"),
    "skulde": ("modality", "Uttrykker sammenhengen plikt, plan, forventning eller hypotese?"),
    "maatte": ("modality", "Er det nødvendighet, tillatelse eller en slutning?"),
    "kunde": ("ambiguity", "Er dette en verbalform eller et substantiv? Hvilke ord støtter lesningen?"),
    "vilde": ("modality", "Er dette vilje, fremtid sett fra fortiden, eller en hypotetisk situasjon?"),
    "blev": ("grammar", "Er det en endring, en passiv konstruksjon eller en annen bruk?"),
    "saaledes": ("discourse", "Viser ordet til fremgangsmåte, følge eller tidligere utsagn?"),
    "tarv": ("historical_concept", "Hvilket behov eller hensyn omtales, og hvem gjelder det?"),
    "tugt": ("historical_concept", "Hvilken praksis eller norm beskrives? Undersøk samtidens bruk."),
    "fruentimmer": ("historical_concept", "Hvem omtales, og hvilken tone eller sosial kategori uttrykkes?"),
    "stand": ("ambiguity", "Er det sosial posisjon, tilstand, evne eller noe annet?"),
    "byrd": ("historical_concept", "Hvilken betydning har avstamning eller sosial posisjon her, om noen?"),
    "dannelse": ("historical_concept", "Er det en prosess, utdanning, kulturell norm eller en annen bruk?"),
    "ære": ("historical_concept", "Hvem tilskriver hvem verdi eller anseelse, og i hvilken situasjon?"),
    "dyd": ("historical_concept", "Hvilken egenskap eller norm vurderes, og av hvem?"),
    "pligt": ("historical_concept", "Hvem forventes å gjøre hva, og hvor kommer forventningen fra?"),
    "plikt": ("historical_concept", "Hvem forventes å gjøre hva, og hvor kommer forventningen fra?"),
    "sind": ("historical_concept", "Hvilken mental eller følelsesmessig tilstand kan konteksten vise?"),
    "forlegen": ("ambiguity", "Hvilken situasjon beskrives, og finnes det flere plausible lesninger?"),
    "væsen": ("ambiguity", "Er det en skapning, en egenskap, en ordning eller en annen bruk?"),
    "værelse": ("ambiguity", "Hvilket fenomen betegnes i dette avsnittet?"),
    "ånd": ("historical_concept", "Er sammenhengen religiøs, intellektuell, kulturell eller noe annet?"),
    "aand": ("historical_concept", "Er sammenhengen religiøs, intellektuell, kulturell eller noe annet?"),
    "hjem": ("ambiguity", "Er det et sted, en tilhørighet, en retning eller en annen bruk?"),
}

def annotations(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Original passage required")
    out = []
    for token in WORD.finditer(text):
        original = token.group()
        rule = QUESTIONS.get(original.casefold())
        if rule is None:
            continue
        category, question = rule
        out.append(dict(start=token.start(), end=token.end(), original=original,
                        category=category, question=question,
                        grammatical_function="", contextual_meaning="",
                        alternative_readings=[], evidence_spans=[], explanation="",
                        historical_context="", uncertainty="", reviewer="",
                        dictionary_evidence=[], decision="pending",
                        context_checked=False, rights_checked=False))
    return out

def prepare(sheet):
    # Reuse the existing passage identity/duplicate checks, even for passages
    # without spelling prompts. This is not a substitute for archive replay.
    spelling_prepare(sheet)
    rows = []
    for work in sheet["works"]:
        for row in work["passages"]:
            item = row["item"]
            text = item["text"]
            matches = annotations(text)
            if not matches:
                continue
            rows.append(dict(source=dict(archive_sha256=sheet["archive_sha256"],
                member=work["path"], member_sha256=work["xml_sha256"],
                ordinal=item["locator"][1], passage_sha256=item["sha256"],
                group=item["group"], split=item["split"]),
                original_text=text, annotations=matches,
                language_verified=False, training_approved=False))
    return dict(format=FORMAT, source_worksheet_sha256=fingerprint(sheet),
                rows=rows, original_text_modified=False, rights_verified=False,
                training_approved=0, training_started=False)

def summary(study):
    if study["format"] != FORMAT:
        raise ValueError("Unexpected study format")
    rows = study["rows"]
    categories = Counter()
    terms = set()
    for row in rows:
        text = row["original_text"]
        if digest(text) != row["source"]["passage_sha256"]:
            raise ValueError("Passage changed")
        if row["annotations"] != annotations(text):
            raise ValueError("Expected untouched pending contextual annotations")
        for entry in row["annotations"]:
            categories[entry["category"]] += 1
            terms.add(entry["original"].casefold())
    return dict(passages=len(rows), works=len({r["source"]["member"] for r in rows}),
                groups=len({r["source"]["group"] for r in rows}),
                splits=dict(sorted(Counter(r["source"]["split"] for r in rows).items())),
                contextual_prompts=sum(categories.values()), distinct_terms=len(terms),
                categories=dict(sorted(categories.items())), reviewed_glosses=0,
                original_text_modified=False, rights_verified=False,
                training_approved=0, training_started=False)
