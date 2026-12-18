"""Descriptive content index for review, not a semantic or proficiency verdict."""
from collections import Counter
import re
import unicodedata

from pilot_language_profile import WORD, SENTENCE_END

VERSION = "4.2"
# Fixed, inspectable Norwegian lexical signals, not learned categories.
TOPICS = {
    "nature_environment": {"natur", "skog", "skogen", "fjell", "elv", "klima", "miljø", "utslipp", "arter", "hav"},
    "work_economy": {"arbeid", "arbeider", "jobb", "lønn", "økonomi", "budsjett", "inntekt", "utgifter", "bedrift", "arbeidsplass"},
    "education_knowledge": {"skole", "skolen", "elever", "lærer", "undervisning", "utdanning", "kunnskap", "forskning", "universitet", "eksamen"},
    "health_care": {"helse", "sykdom", "sykehus", "lege", "pasient", "behandling", "omsorg", "sykepleier", "medisin", "helsetjenester"},
    "society_governance": {"kommune", "kommunen", "kommunestyret", "vedtak", "demokrati", "valg", "forskrift", "lov", "politikk", "utvalg"},
    "arts_culture": {"kunst", "musikk", "teater", "film", "dikt", "roman", "litteratur", "maleri", "kultur", "forfatter"},
    "relationships_emotions": {"venn", "venner", "familie", "kjærlighet", "sorg", "glede", "frykt", "savnet", "ensomhet", "vennskap"},
    "place_travel": {"reise", "reisen", "tog", "buss", "stasjon", "flyplass", "by", "landsby", "gate", "hotell"},
    "history_time": {"historie", "fortiden", "århundre", "krig", "fred", "historisk", "middelalderen", "generasjon", "minner", "fortid"},
    "technology_science": {"teknologi", "datamaskin", "programvare", "system", "algoritme", "energi", "elektrisitet", "måling", "eksperiment", "laboratorium"},
}
NARRATIVE = {"plutselig", "deretter", "senere", "omsider", "fortalte", "gikk", "kom", "husket", "oppdaget"}
ARGUMENT = {"fordi", "derfor", "følgelig", "imidlertid", "likevel", "dersom", "ettersom", "hvorfor"}
PROCEDURE = {"først", "deretter", "til slutt", "trinn", "instruksjon", "prosedyre", "gjenta"}
GENRES = ("dialogue", "narrative", "argumentative", "procedural", "administrative")
# Punctuation is only an approximation; these markers avoid obvious splitting.
ABBREVIATION = re.compile(r"\b(?:f\.eks|bl\.a|dvs|osv|ca|nr|kl|jf|mfl|mht|dr)\.", re.I)
DECIMAL = re.compile(r"(?<=\d)\.(?=\d)")
END = re.compile(r'[.!?…]+[»”"’)]*(?=\s|$)')


def content_profile(text, source):
    text = unicodedata.normalize("NFC", text) if isinstance(text, str) else ""
    words = [w.casefold() for w in WORD.findall(text)]
    unique = set(words)
    scores = {k: len(unique & lexicon) for k, lexicon in TOPICS.items()}
    # Repetition of one word never creates evidence of a topic.
    topics = sorted(k for k, v in scores.items() if v >= 2)
    top = max((scores[k] for k in topics), default=0)
    leaders = [k for k in topics if scores[k] == top]
    primary = leaders[0] if len(leaders) == 1 else None
    status = "unclassified" if not topics else "ambiguous" if len(leaders) > 1 else "candidate"
    genres = []
    if re.search(r'(?:^|\n)\s*[–—-]\s+|«', text):
        genres.append("dialogue")
    if len(unique & NARRATIVE) >= 2:
        genres.append("narrative")
    if len(unique & ARGUMENT) >= 2:
        genres.append("argumentative")
    procedure = len(unique & (PROCEDURE - {"til slutt"})) + bool(re.search(r"\btil slutt\b", text, re.I))
    if procedure >= 2:
        genres.append("procedural")
    if source == "municipal" and len(unique & TOPICS["society_governance"]) >= 2:
        genres.append("administrative")
    # Descriptive complexity only: neither grammatical difficulty nor CEFR.
    scrubbed = DECIMAL.sub("", ABBREVIATION.sub("", text))
    sentence_count = len(END.findall(scrubbed))
    n = len(words)
    long_words = sum(len(w) >= 7 for w in words)
    complete = bool(SENTENCE_END.search(scrubbed)) and sentence_count > 0
    avg = round(n / sentence_count, 2) if sentence_count else None
    long_share = round(long_words / n, 4) if n else None
    lix = round(n / sentence_count + 100 * long_words / n, 2) if complete and n >= 30 and sentence_count >= 2 else None
    band = ("insufficient" if lix is None else "lower" if lix < 35
            else "middle" if lix < 50 else "higher")
    return {"topic_candidates": topics, "primary_topic": primary,
            "topic_status": status, "topic_signal_counts": {k: scores[k] for k in topics},
            "genre_signals": sorted(genres),
            "complexity": {"word_count": n, "sentence_end_estimate": sentence_count,
                           "long_word_count": long_words, "mean_words_per_sentence": avg,
                           "long_word_share": long_share, "lix_estimate": lix,
                           "band": band},
            "topic_verified": False, "genre_verified": False,
            "proficiency_verified": False}


def summarize_content(profiles):
    topics, primary, status, genres, bands = (Counter() for _ in range(5))
    total = 0
    for p in profiles:
        total += 1
        topics.update(p["topic_candidates"])
        primary[p["primary_topic"] or "none"] += 1
        status[p["topic_status"]] += 1
        genres.update(p["genre_signals"])
        bands[p["complexity"]["band"]] += 1
    return {"version": VERSION, "total": total,
            "topic_candidates": dict(sorted(topics.items())),
            "primary_topics": dict(sorted(primary.items())),
            "topic_status": dict(sorted(status.items())),
            "genre_signals": dict(sorted(genres.items())),
            "complexity_bands": dict(sorted(bands.items())),
            "topic_verified": False, "genre_verified": False,
            "proficiency_verified": False}
