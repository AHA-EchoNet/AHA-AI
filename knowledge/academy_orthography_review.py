"""Conservative orthography review triage, not language classification.

Historical Danish-Norwegian, contemporary Bokmal, Nynorsk, dialect and
quoted speech may coexist. Never normalize or relabel original text.
"""
from collections import Counter
import unicodedata
from pilot_language_profile import WORD

# Distinct forms rather than repeated word counts. Avoid ambiguous
# short forms such as "me", "eg" alone, and isolated "aa".
SIGNALS={
    "historical": frozenset("mig dig sig efter ogsaa hvad skulde maatte kunde vilde blev saaledes".split()),
    "bokmal": frozenset("meg deg seg etter også hva hvordan ikke ble skulle måtte".split()),
    "nynorsk": frozenset("ikkje kva korleis dykk noko nokon mykje berre frå sjølv vore".split()),
    "dialect": frozenset("dokker itte veitj mæ dæ".split()),
}
MIN_DISTINCT=2


def orthography(text, hint):
    if not isinstance(text,str) or not text.strip():
        raise ValueError("Expected original passage")
    words=[w.casefold() for w in WORD.findall(unicodedata.normalize("NFC",text))]
    unique=set(words)
    counts={label:len(unique & forms) for label,forms in SIGNALS.items()}
    active=sorted(label for label,n in counts.items() if n>=MIN_DISTINCT)
    # Any distinctive opposing historical/Nynorsk/dialect form warrants
    # further review even when it does not meet the two-form threshold.
    opposing=[label for label in ("historical","nynorsk","dialect") if counts[label]]
    if len(active)>1 or (active==["bokmal"] and opposing):
        route="mixed_signals_review"
    elif active==["historical"]:
        route="historical_spelling_review"
    elif active==["nynorsk"]:
        route="nynorsk_review"
    elif active==["dialect"]:
        route="dialect_review"
    elif active==["bokmal"] and hint in ("nb","nb-NO","nob"):
        route="bokmal_metadata_and_signals_review"
    elif active==["bokmal"]:
        route="bokmal_signals_metadata_unconfirmed"
    else:
        route="insufficient_signals_review"
    return dict(route=route,distinct_markers=counts,word_count=len(words),
                metadata_bokmal=hint in ("nb","nb-NO","nob"),
                language_verified=False,training_approved=False,text_modified=False)


def summarize(rows):
    counts=Counter()
    markers=Counter()
    total=0
    for row in rows:
        total+=1
        counts[row["route"]]+=1
        markers.update(row["distinct_markers"])
    return dict(passages=total,review_routes=dict(sorted(counts.items())),
                distinct_marker_totals=dict(sorted(markers.items())),
                language_verified=False,training_approved=0,text_modified=False)
