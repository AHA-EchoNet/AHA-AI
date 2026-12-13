"""Closed Norwegian exercise. Source descriptions are supplied by the reader."""
import re
from academy_teacher_13 import VENUES

PLACE = "(?:" + "|".join(VENUES) + ")"
WHY = re.compile(rf"Hvorfor stengte ({PLACE})\?\s+", re.I)
EVENTS = {"strømbruddet": "strømmen gikk", "vannlekkasjen": "det oppsto en vannlekkasje",
          "brannalarmen": "brannalarmen gikk", "oppussingen": "lokalet ble pusset opp"}
SOURCE = re.compile(r"(Rapporten|Driftsloggen|[A-ZÆØÅ][a-zæøå-]{1,29}) "
                    r"(oppgir|sier|skriver|tror|antar) at (.+)")
LABELS = {"rekkefølge": "tidsrekkefølge", "hypotese": "mulig forklaring",
          "påstand": "oppgitt årsak", "dokumenthenvisning": "årsak oppgitt i et dokument",
          "avvist": "avvist årsak", "ukjent": "uklar formulering", "annen": "annet sted"}


def classify(quote, venue):
    source = SOURCE.fullmatch(quote)
    speaker, verb, body = source.groups() if source else (None, None, quote)
    if speaker in {"Ingen", "Ikke", "Kanskje", "Få"}:
        return None, "ukjent", None
    body = body.casefold()
    for event, clause in EVENTS.items():
        patterns = (
            ("rekkefølge", rf"{PLACE} stengte (?:etter {event}|etter at {clause})"),
            ("rekkefølge", rf"etter {event} stengte {PLACE}"),
            ("hypotese", rf"{PLACE} (?:stengte kanskje|kanskje stengte) på grunn av {event}"),
            ("hypotese", rf"stengingen av {PLACE} kan skyldes {event}"),
            ("avvist", rf"stengingen av {PLACE} (?:skyldtes ikke|ikke skyldtes) {event}"),
            ("påstand", rf"{PLACE} stengte (?:på grunn av {event}|fordi {clause})"),
            ("påstand", rf"stengingen av {PLACE} skyldtes {event}"),
        )
        for kind, pattern in patterns:
            if not re.fullmatch(pattern, body):
                continue
            if venue not in body.split():
                return speaker, "annen", event
            if verb in {"tror", "antar"}:
                if kind == "avvist":
                    return speaker, "ukjent", event
                if kind == "påstand":
                    kind = "hypotese"
            elif kind == "påstand" and speaker in {"Rapporten", "Driftsloggen"}:
                kind = "dokumenthenvisning"
            return speaker, kind, event
    return speaker, "ukjent", None


def assess_why(text, match):
    venue = match[1].casefold()
    parts = []
    result = dict(venue=venue, status="uavklart", verified=False, parts=parts,
                  exercise="årsak")
    for span in re.finditer(r"[^.;]+|[.;]", text[match.end():]):
        quote = span[0].strip()
        if quote in {"", ".", ";"}:
            continue
        if len(quote) > 250 or len(parts) >= 12:
            parts.clear()
            return result, "Bruk høyst tolv korte utsagn."
        start = match.end() + span.start() + len(span[0]) - len(span[0].lstrip())
        speaker, kind, event = classify(quote, venue)
        parts.append(dict(start=start, end=start+len(quote), quote=quote,
                          speaker=speaker, kind=kind, event=event, label=LABELS[kind]))

    def events(*kinds):
        return {p["event"] for p in parts if p["kind"] in kinds}

    causes = events("påstand", "dokumenthenvisning")
    denied = events("avvist")
    if causes & denied:
        result["status"] = "konflikt"
        return result, "Teksten både oppgir og avviser samme årsak. Kontroller kildene."
    if any(p["kind"] == "ukjent" for p in parts):
        return result, "Jeg kan ikke tolke alle utsagnene. Skriv én forklaring per setning."
    if causes:
        result["status"] = "dokumenthenvisning" if events("dokumenthenvisning") else "påstand"
        messages = []
        for event in sorted(causes):
            if event in events("dokumenthenvisning"):
                messages.append(f"Teksten viser til et dokument som oppgir {event} som årsak.")
            else:
                messages.append(f"Teksten oppgir {event} som årsak.")
        messages.append("Jeg har ikke kontrollert kildene eller årsakssammenhengen.")
        return result, " ".join(messages)
    if denied:
        return result, "Teksten avviser en forklaring uten å fastslå årsaken."
    if events("hypotese"):
        result["status"] = "hypotese"
        return result, "Teksten foreslår en mulig forklaring. Årsaken er fortsatt usikker."
    if events("rekkefølge"):
        result["status"] = "rekkefølge"
        return result, "Teksten sier hva som skjedde først. Tidsrekkefølgen alene viser ikke hvorfor stedet stengte."
    return result, f"Teksten gir ingen tydelig forklaring på hvorfor {venue} stengte."
