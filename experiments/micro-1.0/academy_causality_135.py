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

    return revise(result)


QUESTIONS = {
    "strømbruddet": "Ble strømbruddet oppgitt som grunn i driftsloggen da stedet stengte?",
    "brannalarmen": "Ble stedet stengt som følge av en evakueringsbeskjed da alarmen gikk?",
    "oppussingen": "Viser arbeidsplanen at stedet skulle holde stengt for oppussing akkurat da?",
    "vannlekkasjen": "Knytter skaderapporten vannlekkasjen til beslutningen om å stenge?",
}
ASSERTED = {"påstand", "dokumenthenvisning"}


def compare(result):
    parts = result["parts"]
    rows = result["explanations"] = []
    for event in sorted(EVENTS):
        indices = [i for i, p in enumerate(parts)
                   if p["event"] == event and p["kind"] not in {"annen", "ukjent"}]
        kinds = {parts[i]["kind"] for i in indices}
        if not kinds or kinds == {"rekkefølge"}:
            continue
        if kinds & ASSERTED and "avvist" in kinds:
            status = "konflikt"
        elif "avvist" in kinds and "hypotese" in kinds:
            status = "omstridt hypotese"
        else:
            status = next(k for k in ("dokumenthenvisning", "påstand", "hypotese", "avvist")
                          if k in kinds)
        rows.append(dict(event=event, status=status, part_indices=indices,
                         question=QUESTIONS[event]))

    statuses = {row["status"] for row in rows}
    unknown = any(p["kind"] == "ukjent" for p in parts)
    if "konflikt" in statuses:
        result["status"] = "konflikt"
    elif not unknown:
        if len([r for r in rows if r["status"] != "avvist"]) > 1:
            result["status"] = "flere forklaringer"
        elif statuses & ASSERTED:
            result["status"] = next(iter(statuses & ASSERTED))
        elif "hypotese" in statuses:
            result["status"] = "hypotese"
        elif not rows and any(p["kind"] == "rekkefølge" for p in parts):
            result["status"] = "rekkefølge"

    messages = []
    if unknown:
        messages.append("Jeg kan ikke tolke alle utsagnene. Vurderingen gjelder bare dem jeg forstår.")
    if result["status"] == "flere forklaringer":
        messages.append("Flere forklaringer er mulige. De kan ha virket sammen.")
    descriptions = {
        "konflikt": "oppgis og avvises som årsak",
        "omstridt hypotese": "foreslås som en mulig årsak, men avvises også",
        "dokumenthenvisning": "oppgis som årsak i et dokument ifølge teksten",
        "påstand": "oppgis som årsak i teksten",
        "hypotese": "foreslås som en mulig årsak",
        "avvist": "avvises som årsak i teksten",
    }
    for row in rows:
        messages.append(f"{row['event'].capitalize()} {descriptions[row['status']]}.")
    if any(p["kind"] == "rekkefølge" for p in parts):
        messages.append("Tidsrekkefølgen alene viser ikke hvorfor stedet stengte.")
    if rows:
        messages.append("Jeg har ikke kontrollert kildene eller årsakssammenhengen.")
        messages.extend(row["question"] for row in rows)
    if not messages:
        messages.append(f"Teksten gir ingen tydelig forklaring på hvorfor {result['venue']} stengte.")
    return result, " ".join(messages)


def revise(result):
    """Replay statements in input order without trusting stored assessments."""
    result, message = compare(result)
    parts = result["parts"]
    history = result["revisions"] = []
    previous = {}
    for index, part in enumerate(parts):
        snapshot, _ = compare(dict(status="uavklart", venue=result["venue"],
                                   parts=parts[:index+1]))
        current = {row["event"]: row["status"] for row in snapshot["explanations"]}
        event = part["event"]
        before, after = previous.get(event), current.get(event)
        history.append(dict(part_index=index, event=event, before=before, after=after,
                            changed=before != after, overall=snapshot["status"]))
        previous = current

    updates = []
    for step in history[1:]:
        if not step["changed"]:
            continue
        number = step["part_index"] + 1
        event = step["event"]
        if step["before"]:
            updates.append(f"Utsagn {number} endrer vurderingen av {event} "
                           f"fra «{step['before']}» til «{step['after']}».")
        else:
            updates.append(f"Utsagn {number} introduserer {event} som «{step['after']}».")
    return result, " ".join(updates + [message])
