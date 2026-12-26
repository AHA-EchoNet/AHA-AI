"""Source-aware descriptive language signals; not a grammar or rights verdict."""
import re
import unicodedata

VERSION = "4.1"
REGISTERS = {"speech": "spoken", "literature": "literary",
             "municipal": "administrative"}
FILLERS = {"eh", "øh", "hm", "hmm", "øhm"}
HISTORICAL = {"aa", "thi", "efter", "ogsaa", "kunde", "skulde", "vilde",
              "hvad", "hvorledes", "saa", "maatte", "blev"}
NYNORSK = {"ikkje", "eg", "me", "dykk", "noko", "nokon", "mykje", "berre",
           "frå", "kva", "korleis"}
ADMIN = {"vedtak", "saksframlegg", "saksfremlegg", "innstilling",
         "forskrift", "høring", "høyring", "utvalget", "kommunestyret"}
CONNECTORS = {"fordi", "derfor", "dersom", "likevel", "mens", "selv",
              "siden", "ettersom", "hvis", "således", "imidlertid"}
WORD = re.compile(r"[^\W\d_]+(?:[-’'][^\W\d_]+)*", re.UNICODE)
SENTENCE_END = re.compile(r'[.!?…]+(?:[»”"’)]*)\s*$')


def profile(text, source, language_hint=None):
    """Return fixed vocabulary of descriptive counts and review prompts only.

    Source supplies expected register, not a proven genre. Tokens and signals
    are deliberately not returned, nor is any corrected text.
    """
    if not isinstance(text, str):
        text = ""
    t = unicodedata.normalize("NFC", text)
    words = [w.casefold() for w in WORD.findall(t)]
    register = REGISTERS.get(source, "unknown")
    counts = {
        "word_count": len(words),
        "distinct_word_count": len(set(words)),
        "long_words": sum(len(w) >= 12 for w in words),
        "connective_markers": sum(w in CONNECTORS for w in words),
        "speech_markers": sum(w in FILLERS for w in words),
        "historical_markers": sum(w in HISTORICAL for w in words),
        "nynorsk_markers": sum(w in NYNORSK for w in words),
        "administrative_markers": sum(w in ADMIN for w in words),
        "immediate_repetitions": sum(a == b for a, b in zip(words, words[1:])),
        "sentence_end_markers": len(re.findall(r"[.!?…]+", t)),
        "dialogue_markers": len(re.findall(r'(?:^|\n)\s*[–—-]\s+|«', t)),
    }
    prompts = []
    if counts["historical_markers"] >= 2:
        prompts.append("historical_spelling_context")
    if counts["nynorsk_markers"] >= 2:
        prompts.append("language_variety_review")
    if counts["speech_markers"] >= 1:
        prompts.append("transcription_context" if register == "spoken"
                       else "quoted_speech_context")
    if counts["immediate_repetitions"]:
        prompts.append("repetition_context")
    if counts["dialogue_markers"]:
        prompts.append("dialogue_context")
    if words and not SENTENCE_END.search(t):
        prompts.append("possible_fragment_context")
    if register == "administrative" and len(words) >= 35 and counts["sentence_end_markers"] <= 1:
        prompts.append("administrative_readability_review")
    if language_hint not in ("nb", "nb-NO", "nob"):
        prompts.append("language_metadata_unconfirmed")
    return {"register_hint": register, "metrics": counts,
            "review_prompts": sorted(prompts),
            "grammar_verified": False, "language_verified": False}


def summarize(profiles):
    """Fixed aggregate schema, without original words or passages."""
    from collections import Counter
    registers = Counter()
    prompts = Counter()
    metrics = Counter()
    for row in profiles:
        registers[row["register_hint"]] += 1
        prompts.update(row["review_prompts"])
        metrics.update(row["metrics"])
    return {"version": VERSION, "registers": dict(sorted(registers.items())),
            "review_prompts": dict(sorted(prompts.items())),
            "metrics": dict(sorted(metrics.items())),
            "grammar_verified": False, "language_verified": False}
