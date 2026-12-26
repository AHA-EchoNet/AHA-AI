"""Bounded local demo dialogue. Browser-supplied observations are never corpus facts."""
import re

import academy_evidence_reasoning as evidence
from academy_review_explanations import _synthesis
from academy_review_hypotheses import _track
from academy_hypothesis_history import _evolve
from academy_hypothesis_review import analyze
from academy_review_feedback import plan as plan_checks
from pilot_rights_registry import fingerprint
from knowledge import reviewed_paragraph_text, reviewed_limit_text
from role_find import reviewed_question_key, subject_query, topic_description_query, mechanism_question_from_topic, language_query, generic_definition_query, comparison_query, REVIEWED_QUESTION_SELECTOR, REVIEWED_POLARITY_SELECTOR, LIMIT_SELECTOR, location_question, limit_question, polarity_question, calendar_relation_message

class DialogueError(ValueError):
    pass


TERM = r"[a-zæøå][a-zæøå0-9-]{0,30}"
STATEMENT = re.compile(
    rf"kilde ({TERM})(?: \(({TERM}), ({TERM})\))?: ({TERM}) er (ikke )?({TERM})[.]?")
FOLLOW = {"hvem sier det", "hva endret seg", "hvilke regler falt bort", "hva bygger du det på", "hva er kilden", "vis kilden", "forklar mer",
          "hva vet vi", "hvorfor", "hva bør vi teste", "hva bør vi undersøke",
          "fortell mer", "hva vet vi om dette", "hva vet vi om det",
          "hvorfor skjer det", "hvordan skjer det", "hvordan virker det"}
HELP = "Prøv «Kilde A: Prøven er varm.» eller «Kilde B (kveld, måling): Prøven er ikke varm.»"


def _followup(text):
    """Full utterances only. Do not discard a new subject or a negation."""
    value = " ".join(text.lower().split()).rstrip("?.!").strip()
    forms = (
        ("vis kilden", r"(?:har du (?:en )?kilde(?:r)?(?: til (?:det|dette))?|"
                       r"hvor (?:fant|fikk) du (?:dette|det|den opplysningen|denne opplysningen))"),
        ("hvem sier det", r"hvem (?:sier|skrev|hevder) (?:det|dette)"),
        ("vis kilden", r"(?:kan du |vil du )?vis(?:e)? (?:meg )?(?:kilden|kildene)(?: dine)?"),
        ("vis kilden", r"(?:hvor (?:har du (?:det|dette) fra|står (?:det|dette))|"
                       r"hvilke[n]? kilde[r]? (?:brukte|bruker) du|hva er kildene dine)"),
        ("hva bør vi teste", r"hva (?:kan|bør|burde|skal) (?:vi|jeg) (?:teste|undersøke)(?: nå| videre)?"),
        ("hva bør vi teste", r"hvordan (?:kan|bør|skal) (?:vi|jeg) (?:teste|undersøke) (?:det|dette)"),
        ("hva bør vi teste", r"(?:hva gjør vi (?:nå|videre)|hva (?:er|blir) neste (?:steg|skritt)|hva foreslår du(?: nå)?)"),
        ("hva endret seg", r"(?:hva (?:har endret|forandret) seg|hva er endret)(?: nå)?"),
        ("forklar mer", r"(?:kan du |vil du )?forklar(?:e)? (?:litt )?mer(?: om (?:det|dette))?"),
        ("fortell mer", r"(?:kan du |vil du )?fortell(?:e)? (?:litt )?mer(?: om (?:det|dette))?"),
    )
    return next((intent for intent, regex in forms if re.fullmatch(regex, value)), value)


# A location follow-up may only refer to the last unambiguous place source.
# It is not a general coreference resolver, and it does not infer city types.
PLACE_FOLLOWUP = re.compile(
    r"(?:og )?(?:hvor ligger (?:det|den|stedet)|"
    r"hvilken by (?:er (?:det|den|stedet)(?: i)?|ligger (?:det|den|stedet) i))")


PURPOSE_FOLLOWUP = re.compile(
    r"(?:og )?(?:hva brukes (?:det|den|dette) til|hva bruker de (?:det|den|dette) til)")
DESCRIPTION_FOLLOWUPS={"forklar mer","fortell mer","hva vet vi","hva vet vi om dette","hva vet vi om det"}
MECHANISM_FOLLOWUPS={"hvorfor","hvorfor skjer det","hvordan skjer det","hvordan virker det"}
SOURCE_FOLLOWUPS={"hva bygger du det på","hva er kilden","vis kilden","hvem sier det"}
LIMIT_FOLLOWUPS={"hva er begrensningen","hva er begrensningene","hva kan vi ikke slutte av det","hva kan vi ikke slutte av dette","hva beviser det ikke","hva beviser dette ikke","hva kan kilden ikke fastslå"}


def _grounded_context(question,result):
    """A small replayable identity for existing verified subject or language routes."""
    hits=result.get("evidence",[])
    audit=result.get("answer_audit",{})
    reviewed_question=(audit.get("local_retrieval_only") is True
                       and result.get("grounded",{}).get("method") in (REVIEWED_QUESTION_SELECTOR,REVIEWED_POLARITY_SELECTOR))
    if (not (subject_query(question) or topic_description_query(question) or language_query(question) or generic_definition_query(question) or location_question(question) or limit_question(question) or polarity_question(question) or reviewed_question)
        or result.get("status")!="grounded_answer"
        or len(hits)!=1 or not isinstance(hits[0],dict)
        or (hits[0].get("kind") not in ("subject","writing","language") and not
            (hits[0].get("kind")=="place" and (location_question(question) or polarity_question(question))))
        or not isinstance(result.get("answer"),str) or not result["answer"].strip()
        or audit.get("source_binding_checked") is not True or audit.get("extraction_replayed") is not True):
        return None
    hit=hits[0]
    if not isinstance(hit.get("record_id"),str) or not hit["record_id"]:
        return None
    return {"question":question,"record_id":hit["record_id"],"evidence_sha256":fingerprint(hit)}


def _validate_grounded_context(bound, *, local_reviewed_question=False):
    if (not isinstance(bound,dict) or set(bound)!={"question","record_id","evidence_sha256"}
        or not isinstance(bound["question"],str) or not 1<=len(bound["question"])<=2000
        or not isinstance(bound["record_id"],str) or not 1<=len(bound["record_id"])<=200
        or not isinstance(bound["evidence_sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",bound["evidence_sha256"])):
        raise DialogueError("Invalid grounded follow-up state")
    if not (local_reviewed_question or subject_query(bound["question"]) or topic_description_query(bound["question"]) or language_query(bound["question"]) or generic_definition_query(bound["question"]) or location_question(bound["question"]) or limit_question(bound["question"]) or polarity_question(bound["question"])):
        raise DialogueError("Invalid grounded question")


def _replay_bound_source(bound,title,search):
    before=search(bound["question"],title)
    hits=before.get("evidence",[])
    if (_grounded_context(bound["question"],before)!=bound or len(hits)!=1
            or hits[0].get("title")!=title):
        return None
    return before


def _source_replay_response(title,bound,live,message):
    # The existing audit already revalidated the original extraction. The
    # current turn displays that prior evidence, not a new grounded answer.
    result=_reply(message,[])
    result["evidence"]=live["evidence"]
    result["answer_audit"]={**live["answer_audit"],"kind":"source_replay"}
    result["dialogue"]={"title":title,"grounded_context":bound}
    return result


def _connections_for_source(title,learning_plan,bound,search,connections):
    # Exact prior source can disambiguate same-title graph records, but only
    # after the original extraction and evidence fingerprint are rechecked.
    if bound is None:
        return connections(title,learning_plan)
    if _replay_bound_source(bound,title,search) is None:
        return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.",[])
    result=connections(title,learning_plan,anchor_id=bound["record_id"])
    state=result.get("dialogue",{})
    if state.get("title")==title and state.get("connection_mode") in ("plan","related"):
        state["grounded_context"]=bound
    return result


def _purpose_followup(title,topic,turns,bound,draft,search):
    if not title or not bound or turns or (topic and topic.casefold()!=title.casefold()):
        return _reply("Hva brukes hva til? Skriv hvilket begrep eller virkemiddel du mener.",turns)
    if draft:
        result=_reply("Slå av eksperimentell modelltekst for denne kildeoppfølgingen.",[])
        result["dialogue"]={"title":title,"grounded_context":bound}
        return result
    # Client state is only a hint. Re-run the verified extraction against the
    # live exact title and fail closed if the old source or quote changed.
    parsed=subject_query(bound["question"])
    if not parsed or parsed[0]!="instrument":
        return _reply("Hvilket virkemiddel mener du? Still et konkret spørsmål om hva som brukes.",[])
    before=_replay_bound_source(bound,title,search)
    if before is None:
        return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still spørsmålet på nytt.",[])
    if not re.fullmatch(r"[^\W\d_]+(?:-[^\W\d_]+)*\.",before["answer"]):
        return _reply("Jeg finner ikke et entydig virkemiddel i den samme kilden.",[])
    actor=parsed[1][0].removesuffix(" bruker ")
    instrument=before["answer"][:-1]
    result=search(f"Hva bruker {actor} {instrument} til?",title)
    found=result.get("evidence",[])
    if (result.get("status")!="grounded_answer" or len(found)!=1
            or found[0].get("title")!=title or fingerprint(found[0])!=bound["evidence_sha256"]):
        return _reply("Jeg finner ikke et entydig formål i den samme kilden.",[])
    result["message"]=f"Du spør om {instrument.lower()}. Formålet står i den samme kilden."
    result["dialogue"]={"title":title,"grounded_context":bound}
    return result


def _place_followup(title, topic, turns, search):
    if not title or turns or (topic and topic.casefold() != title.casefold()):
        return _reply("Hvilket sted mener du? Skriv navnet på stedet.", turns)
    if not re.search(r"[a-zæøå0-9]", title.lower()):
        raise DialogueError("Invalid title")
    result = search(title, title)
    hits = result["evidence"]
    # The verified index must return exactly one source with the same title.
    # Do not turn a title-only match, another source type, or several candidates
    # into a direct answer to the new question.
    if (result["status"] != "sources_found" or len(hits) != 1
            or hits[0]["title"] != title or hits[0]["kind"] != "place"):
        return _reply("Jeg kan ikke knytte spørsmålet til én tydelig stedskilde. "
                      "Skriv navnet på stedet.", [])
    sentence = re.compile(rf"{re.escape(title)} ligger (?:i|ved|på|nær) .+",
                          re.IGNORECASE)
    # Return only the actual full location sentence, never an invented city.
    # Other wording remains a source candidate, not a location inference.
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", hits[0]["quote"])
                 if sentence.fullmatch(part.strip())]
    if len(sentences) != 1:
        return _reply("Jeg fant stedskilden, men ingen entydig setning om beliggenheten. "
                      "Spør med stedets navn.", [])
    result["message"] = f"Du spør om «{title}». Kilden sier: «{sentences[0]}»"
    result["dialogue"] = {"title": title}
    return result


def _parse(text):
    if not isinstance(text, str) or len(text) > 180:
        raise DialogueError("Invalid observation")
    match = STATEMENT.fullmatch(text.strip().lower())
    if not match:
        raise DialogueError("Unknown observation form")
    return match.groups()


def _reply(message, turns):
    return dict(status="dialogue", answer=None, evidence=[], message=message,
                dialogue={"turns": turns}, canonical_write=False, truth_verified=False)


def _review(turns, draft, predict, budget, follow=""):
    sources, labels = [], {}
    subject = prop = None
    for i, turn in enumerate(turns):
        origin, period, method, noun, neg, adjective = _parse(turn)
        if subject and (subject, prop) != (noun, adjective):
            raise DialogueError("Mixed claims")
        subject, prop = noun, adjective
        phrase = "ikke er" if neg else "er"
        item = evidence.source(origin, str(i), f"Observasjonen i chat viser at {noun} {phrase} {prop}.")
        sources.append(item)
        labels[item["id"]] = dict(period=period, method=method) if period else {}
    target = evidence.claim("chat", subject, prop)
    # Replay only the explicit observations in this tab. No database or shared session.
    frames, tracks = [], []
    for count in range(1, len(sources)+1):
        receipt = evidence.assess(target, sources[:count])
        rows = [dict(origin=r["origin"], polarity=r["polarity"],
                     ref=dict(source_id=r["source_id"], start=r["start"]), **labels[r["source_id"]])
                for r in receipt["observations"]]
        data = dict(entry_id="chat", claim=target, observations=rows,
                    evidence_sha256=receipt["receipt_sha256"])
        model = _track(data)
        report = dict(tracks=[model], exceptions=[])
        tracks = _evolve(tracks, dict(tracks=[data]), report)
        frames.append(dict(sequence=count, through=count, tracks=tracks,
                           head=fingerprint(data), report=report))
    analysis = _synthesis(rows)
    from academy_review_explanations import compare_contexts
    context_review = compare_contexts(rows)
    review = analyze(frames)
    tasks = plan_checks(frames)["tasks"]
    names = {"origin": "kildeopphav", "period": "tidsrom", "method": "metode"}
    changes = [dict(turn=f["sequence"], rule=" og ".join(names[k] for k in f["hypothesis"].split("+")),
                    witnesses=[int(next(s["locator"] for s in sources
                                if s["id"] == e["ref"]["source_id"])) + 1 for e in f["evidence"]])
               for f in review["refutations"]]
    yes, no = receipt["support_origins"], receipt["challenge_origins"]
    claim = f"{subject} er {prop}"
    def joined(values):
        return ", ".join(values[:-1]) + " og " + values[-1] if len(values)>1 else values[0]

    if yes and no:
        context_messages = {
            "different_recorded_conditions": "De motsatte utfallene gjelder ulike registrerte tidsrom eller metoder. Det er ikke nødvendigvis en motsetning.",
            "context_unresolved": "Vi mangler tidsrom eller metode for å avgjøre om utfallene er sammenlignbare.",
            "same_recorded_conditions": "Det er rapportert motsatte utfall ved samme registrerte tidsrom og metode. Det er en mulig motsetning som bør undersøkes.",
            "mixed_comparability": "Sammenlignbarheten varierer mellom parene.",
        }
        if context_review["status"] == "mixed_comparability":
            details=[]
            for k in ("same_recorded_conditions","different_recorded_conditions","context_unresolved"):
                if context_review["counts"][k]:
                    details.append(context_messages[k])
            context_messages["mixed_comparability"] += " " + " ".join(details)
        message = (f"Kildene rapporterer ulike utfall om «{claim}». {joined([x.upper() for x in yes])} støtter påstanden, "
                   f"mens {joined([x.upper() for x in no])} taler mot den. " +
                   context_messages[context_review["status"]] + " " + analysis["synthesis"])
        if receipt["within_origin_conflicts"]:
            message += " Samme kilde har rapportert begge utfall. Kontroller originalen og betingelsene."
        if model["missing"]:
            message += " Tidsrom eller metode mangler for noen av observasjonene."
        elif model["next_observation"]:
            c = model["next_observation"]["context"]
            message += f" Prøv samme test med kilde {c['origin'].upper()} ({c['period']}, {c['method']})."
        elif model["hypotheses"]:
            message += " " + model["hypotheses"][0]["falsifier"]
    else:
        origins = yes or no
        label = "Kilde " if len(origins) == 1 else "Kildene "
        message = (label + ", ".join(origins).upper() +
                   f" {'støtter' if yes else 'utfordrer'} «{claim}». Det er ikke uavhengig bekreftet.")
    if follow in {"hvem sier det", "hva bygger du det på", "hva er kilden", "vis kilden"}:
        message = "Jeg bygger bare på opplysningene du skrev. " + " ".join(turns)
    elif follow in {"hva bør vi teste", "hva bør vi undersøke"}:
        plan = model["next_observation"]
        if plan:
            labels = {"origin": "kildeopphav", "period": "tidsrom", "method": "metode"}
            c = plan["context"]
            def challenged(outcome):
                rules = plan["predictions"][outcome]
                noun = "regelen" if len(rules) == 1 else "reglene"
                return noun + " om " + joined([labels[k] for k in rules])
            positive, negative = challenged("support"), challenged("challenge")
            change = {"origin":"kilde", "method":"metode", "period":"tidsrom"}[plan["changed"]]
            message = (f"Endre bare {change}. Prøv kilde {c['origin'].upper()} "
                       f"({c['period']}, {c['method']}). "
                       f"Hvis «{claim}» får støtte, utfordres {negative}. "
                       f"Ved motsatt utfall utfordres {positive}.")
        elif yes and no and model["missing"]:
            message = ("Be begge kildene gjenta observasjonen på samme tidspunkt med samme metode. "
                       "Da kan vi undersøke om de fortsatt får ulike resultater.")
        elif not (yes and no):
            message = "Gjenta observasjonen med en annen kilde. Bruk samme tidsrom og metode."
    if follow in {"hva endret seg", "hvilke regler falt bort"}:
        message = " ".join(
            f"Observasjon {c['witnesses'][0]} og {c['witnesses'][1]} gir motsatte utfall "
            f"ved samme {c['rule']}. Regelen om {c['rule']} holder derfor ikke."
            for c in changes) or "Ingen tidligere regel er avkreftet av opplysningene så langt."
        if review["unresolved"]:
            message += " Noen regler mangler kontekst for å kunne vurderes."
    elif not follow and changes and changes[-1]["turn"] == len(turns):
        message += " En tidligere regel falt bort. Spør «Hva endret seg?»."
    if tasks and follow in {"hva bør vi teste", "hva bør vi undersøke"}:
        if tasks[0]["action"] != "compare_alternatives":
            message = tasks[0]["check"] + " " + message
    result = _reply(message, turns)
    result["review"] = dict(status=receipt["status"], sources=turns, changes=changes, hypotheses=model["hypotheses"],
                            next_observation=model["next_observation"], missing=model["missing"], context_comparison=context_review)
    if draft and yes and no:
        # Short, explicitly opted-in prompt. No memory, previous questions or raw chat log.
        prompt = f"{subject} er {prop}. {subject} er ikke {prop}. Hva bør vi teste?"
        if budget is None or not budget(prompt):
            result["experimental_generation"] = dict(status="context_too_long")
        else:
            sample = predict(prompt)
            result["experimental_generation"] = dict(status="unverified", text=sample["continuation"],
                                                      valid_utf8=sample["valid_utf8"])
    return result


def _model_check(positive, negative, expected, predict, budget):
    """Use only a synthetic example of the same polarity pattern."""
    prompt = "X varm?"
    if positive:
        prompt += " A: ja."
    if negative:
        prompt += " B: nei."
    prompt += " Vurder:"
    try:
        if not predict or not budget or not budget(prompt):
            return "unavailable"
        prediction = predict(prompt)
        if prediction.get("valid_utf8") is not True:
            return "invalid"
        text = prediction.get("continuation")
        if not isinstance(text,str):
            return "invalid"
        return "matched" if text.strip().casefold() in {expected, expected+"."} else "rejected"
    except Exception:
        return "unavailable"


def _compare_opinion(result, entry, sources, draft, predict, budget):
    normalized = re.sub(rf"^({TERM}) ikke er ({TERM})$",r"\1 er ikke \2",entry.value)
    match = re.fullmatch(rf"({TERM}) er (ikke )?({TERM})", normalized)
    if not match:
        result["message"] += " Jeg kan bare sammenligne enkle påstander på formen «prøven er varm»."
        return
    noun, negated, prop = match.groups()
    selected = [s for s in sources if _parse(s)[3::2] == (noun,prop)]
    check = dict(statement=entry.number, matches=len(selected), status="insufficient",
                 supporting=[], challenging=[], model="off", verified=False)
    result["comparison"] = check
    if not selected:
        result["message"] += " Ingen av observasjonene gjelder denne påstanden."
        return
    # Use the same evidence engine as the source dialogue. Its target is positive.
    reviewed = _review(selected,False,None,None)
    result["review"] = reviewed["review"]
    for source in selected:
        origin,_,_,_,neg,_ = _parse(source)
        group = check["supporting" if bool(neg)==bool(negated) else "challenging"]
        if origin not in group:
            group.append(origin)
    yes, no = check["supporting"], check["challenging"]
    check["status"] = "konflikt" if yes and no else "støtte" if yes else "motstand"
    parts = []
    for origins,verb in ((yes,"støtter"),(no,"utfordrer")):
        if origins:
            label = "Kilde " if len(origins)==1 else "Kildene "
            parts.append(label+", ".join(origins).upper()+" "+verb+" utsagnet.")
    if yes and no:
        parts.append("Observasjonene spriker. " + _review(
            selected,False,None,None,"hva bør vi teste")["message"])
    if set(yes) & set(no):
        parts.append("Samme kilde er registrert med begge utfall.")
    parts.append("Opplysningene er ikke uavhengig bekreftet.")
    result["message"] += " " + " ".join(parts)
    if draft:
        check["model"] = _model_check(bool(yes),bool(no),
                                      check["status"],predict,budget)


def _start_exercise():
    from academy_context_129 import HELP as exercise_help
    result = _reply(exercise_help, [])
    result["dialogue"] = {"exercise":[]}
    return result


def _comparison_context(question, result, topic):
    evidence=result.get("evidence",[])
    audit=result.get("answer_audit",{})
    if ((result.get("status"),audit.get("kind")) not in {("grounded_comparison","source_comparison"),("grounded_conflict","source_conflict"),("grounded_scoped_reports","source_scope_comparison")}
            or (not 2<=len(evidence)<=8 if result.get("source_report_values") or result.get("scoped_source_reports") else len(evidence)!=2)
            or audit.get("extraction_replayed") is not True):
        return None
    bound={"question":question,"scope":topic or "",
            "evidence_sha256":[fingerprint(hit) for hit in evidence]}
    if result.get("source_report_values"):
        bound["report_conflict"]=True
    if result.get("scoped_source_reports"):
        bound["scoped_year_reports"]=True
    if result.get("reviewed_contrast"):
        bound["contrast_sha256"]=fingerprint(result["reviewed_contrast"])
    if result.get("pending_comparison"):
        bound["pending_relation_sha256"]=fingerprint(result["pending_comparison"])
    return bound


def _with_contrast(result,contrast):
    # Keep the reviewed rationale separate from the extraction audit. Nothing
    # generated from the two descriptions is treated as source text.
    if contrast is not None and result.get("status")=="grounded_comparison":
        reviewed=contrast(result["evidence"])
        if reviewed is not None:
            result["reviewed_contrast"]=reviewed
            result["message"]="De to fagkildene har en eksplisitt gjennomgått kontrast i demomaterialet. Begrunnelsen er ikke uavhengig faktaverifisert."
    return result


def _with_pending_comparison(result,pending):
    audit=result.get("answer_audit",{})
    if (pending is not None and result.get("status")=="grounded_comparison"
            and audit.get("kind")=="source_comparison" and audit.get("extraction_replayed") is True):
        proposal=pending(result["evidence"])
        if proposal is not None:
            result["pending_comparison"]=proposal
            result["message"]="Her er de to fagtekstene og et kildebundet forslag til hvordan de henger sammen. Forslaget er ikke faglig godkjent eller en bekreftet konklusjon."
            result["truth_verified"]=False
            result["canonical_write"]=False
    return result


PAIR_NUMERIC_FOLLOWUPS = {"hvor stor er tallforskjellen", "regn ut forskjellen mellom kildene", "sammenlign tallverdiene", "hvor mye skiller tallene", "hva er differansen", "hvor stor er forskjellen i tallene", "hva er den numeriske forskjellen", "hvor mye større", "hvor mye lavere", "hvor mye mindre", "hvor mye høyere"}

REPORT_CAUSE_FOLLOWUPS = {"hvorfor er tallene forskjellige", "hvorfor er de to tallene forskjellige", "hvorfor er de tre tallene forskjellige",
                          "hva kan forklare at kildene oppgir forskjellige tall", "hvordan kan vi avklare tallforskjellen"}

ATTRIBUTION_FOLLOWUPS = {"hvem har rett","hvorfor oppgir kildene forskjellige navn","hvorfor er navnene forskjellige","hvem utførte arbeidet egentlig","hvordan kan vi undersøke hvem som utførte arbeidet"}
YEAR_SCOPE_FOLLOWUPS = {"hvorfor er årstallene forskjellige","er kildene motstridende","hvilket år er riktig","betyr det at en kilde tar feil","er dette samme hendelse","hva bør vi undersøke for å avklare årstallene","overlapper tidsangivelsene","er periodene forenlige","er periodene motstridende","hva betyr tidsintervallet"}

PAIR_UPDATE_FOLLOWUPS = {"har du en tredje kilde", "hva endrer den tredje kilden", "vis den tredje kilden", "hva vet vi nå med den tredje kilden"}

PAIR_EVIDENCE_FOLLOWUPS = {"hva er forskjellen i kildenes faktiske resultater", "hva endrer den nye kilden", "sammenlign kildenes faktiske resultater"}

PAIR_INVESTIGATION_FOLLOWUPS = {"hvilke alternative forklaringer kan vi undersøke", "hva bør vi undersøke for å skille forklaringene", "undersøk alternative forklaringer"}

PAIR_LIMIT_FOLLOWUPS = {"vis begrensningene i begge kildene", "hva kan vi ikke slutte av disse to kildene",
                        "hvilke begrensninger har de to kildene", "hva kan vi ikke slutte av disse kildene", "vis begrensningene i alle kildene", "hvilke begrensninger har kildene"}

def _pair_limits(evidence, report_group=False):
    # Both complete paragraphs were independently replayed by the retrieval
    # layer. The client cannot provide a limit, and a partial pair is not
    # presented as a complete comparison.
    limits=[]
    if ((not 2<=len(evidence)<=8 if report_group else len(evidence)!=2)
            or len({x.get("record_id") for x in evidence})!=len(evidence)):
        return None
    for hit in evidence:
        quote=hit.get("quote")
        citations=hit.get("citations",[])
        if not reviewed_paragraph_text(quote) or not citations:
            return None
        meta=[c.get("origin",{}).get("local_editorial_summary",{}) for c in citations]
        values=[m.get("reviewed_limit") for m in meta]
        if not all(m.get("reviewed_paragraph") is True for m in meta):
            return None
        if not all(reviewed_limit_text(quote,x) for x in values) or len(set(values))!=1:
            return None
        limits.append(dict(record_id=hit["record_id"],title=hit["title"],limit=values[0]))
    return limits

def _comparison_followup(question,context,topic,draft,search,contrast,pending=None):
    bound=context["comparison_context"]
    if (set(context)!={"comparison_context"} or not isinstance(bound,dict)
            or not {"question","scope","evidence_sha256"}<=set(bound)<= {"question","scope","evidence_sha256","contrast_sha256","pending_relation_sha256","third_source_sha256","selected_observation_ids","selected_source_sha256","report_conflict","scoped_year_reports"}
            or ("report_conflict" in bound and (bound["report_conflict"] is not True or any(k in bound for k in ("contrast_sha256","pending_relation_sha256","third_source_sha256","selected_observation_ids","selected_source_sha256","scoped_year_reports"))))
            or ("scoped_year_reports" in bound and (bound["scoped_year_reports"] is not True or any(k in bound for k in ("contrast_sha256","pending_relation_sha256","third_source_sha256","selected_observation_ids","selected_source_sha256","report_conflict"))))
            or ("contrast_sha256" in bound and (not isinstance(bound["contrast_sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",bound["contrast_sha256"])))
            or ("pending_relation_sha256" in bound and (pending is None or "contrast_sha256" in bound
                 or not isinstance(bound["pending_relation_sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",bound["pending_relation_sha256"])))
            or ("third_source_sha256" in bound and ("pending_relation_sha256" not in bound
                 or not isinstance(bound["third_source_sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",bound["third_source_sha256"])))
            or (("selected_observation_ids" in bound or "selected_source_sha256" in bound) and (
                 "third_source_sha256" not in bound or not isinstance(bound.get("selected_observation_ids"),list)
                 or len(bound["selected_observation_ids"])!=2 or any(not isinstance(x,str) or not x for x in bound["selected_observation_ids"])
                 or len(set(bound["selected_observation_ids"]))!=2
                 or not isinstance(bound.get("selected_source_sha256"),list) or len(bound["selected_source_sha256"])!=2
                 or any(not isinstance(h,str) or not re.fullmatch(r"[a-f0-9]{64}",h) for h in bound["selected_source_sha256"])))
            or not isinstance(bound["question"],str) or not (comparison_query(bound["question"]) or polarity_question(bound["question"]) or bound.get("report_conflict") is True or bound.get("scoped_year_reports") is True)
            or not isinstance(bound["scope"],str) or len(bound["scope"])>160
            or not isinstance(bound["evidence_sha256"],list)
            or (not 2<=len(bound["evidence_sha256"])<=8 if bound.get("report_conflict") is True or bound.get("scoped_year_reports") is True else len(bound["evidence_sha256"])!=2)
            or any(not isinstance(h,str) or not re.fullmatch(r"[a-f0-9]{64}",h) for h in bound["evidence_sha256"])):
        raise DialogueError("Invalid comparison context")
    q=_followup(question)
    if q not in SOURCE_FOLLOWUPS.union(DESCRIPTION_FOLLOWUPS,MECHANISM_FOLLOWUPS,
            YEAR_SCOPE_FOLLOWUPS if bound.get("scoped_year_reports") else set(),
            {"hva er forskjellen","hva skiller dem","hva henger dette sammen med","hva henger det sammen med","hva bør jeg lære først"},PAIR_LIMIT_FOLLOWUPS,PAIR_INVESTIGATION_FOLLOWUPS,PAIR_EVIDENCE_FOLLOWUPS,PAIR_UPDATE_FOLLOWUPS,PAIR_NUMERIC_FOLLOWUPS,REPORT_CAUSE_FOLLOWUPS,ATTRIBUTION_FOLLOWUPS):
        return None
    if (topic or "")!=bound["scope"]:
        return _reply("Emneavgrensningen er endret. Still sammenligningsspørsmålet på nytt.",[])
    if draft:
        result=_reply("Slå av eksperimentell modelltekst for å se det samme kildegrunnlaget.",[])
        result["dialogue"]=context
        return result
    live=_with_pending_comparison(_with_contrast(search(bound["question"],topic),contrast),pending)
    base_bound={k:v for k,v in bound.items() if k not in {"third_source_sha256","selected_observation_ids","selected_source_sha256"}}
    if _comparison_context(bound["question"],live,topic)!=base_bound:
        return _reply("Jeg finner ikke igjen hele det samme kildegrunnlaget. Still sammenligningsspørsmålet på nytt.",[])
    third_hash=bound.get("third_source_sha256")
    existing_update=live.get("pending_comparison",{}).get("evidence_update")
    if third_hash and (not existing_update or fingerprint(existing_update["third_evidence"])!=third_hash):
        return _reply("Jeg finner ikke igjen den samme tredje kilden. Still sammenligningsspørsmålet på nytt.",[])
    # A natural query may select exactly two of the three already validated
    # observations. Bind the actual source passages and keep their order; do
    # not silently widen the user's selection or use the base pair's rationale.
    selected_evidence=None
    if "selected_observation_ids" in bound:
        all_evidence=live["evidence"]+[existing_update["third_evidence"]]
        by={h["record_id"]:h for h in all_evidence}
        if not set(bound["selected_observation_ids"])<=set(by):
            return _reply("Jeg finner ikke igjen de to valgte kildene.",[])
        selected_evidence=[by[r] for r in bound["selected_observation_ids"]]
        if [fingerprint(h) for h in selected_evidence]!=bound["selected_source_sha256"]:
            return _reply("Jeg finner ikke igjen de to valgte kildenes tekstgrunnlag.",[])
        if q in SOURCE_FOLLOWUPS:
            result=_reply("Her er kildegrunnlaget for akkurat de to valgte tallene.",[])
            result["evidence"]=selected_evidence
            result["answer_audit"]={**live["answer_audit"],"kind":"source_replay","source_count":2}
            result["source_replay_requested"]=True
            result["truth_verified"]=False
            result["canonical_write"]=False
            result["dialogue"]={"comparison_context":bound}
            return result
        if q in PAIR_UPDATE_FOLLOWUPS:
            omitted=[h for h in all_evidence if h["record_id"] not in set(bound["selected_observation_ids"])]
            if len(omitted)!=1:
                return _reply("Jeg finner ikke igjen den utelatte kilden.",[])
            result=_reply(f"I den samme registrerte kildegruppen finnes også «{omitted[0]['title']}». Her er alle tre kildeutsagnene. Det er ikke en ny uavhengig godkjenning eller en konklusjon om årsak.",[])
            result["evidence"]=all_evidence
            result["answer_audit"]={**live["answer_audit"],"kind":"source_replay","source_count":3,"third_source_replayed":True}
            result["truth_verified"]=False
            result["canonical_write"]=False
            result["dialogue"]={"comparison_context":{**base_bound,"third_source_sha256":third_hash}}
            return result
        if q in {"hva er forskjellen","hva skiller dem"}:
            q="regn ut forskjellen mellom kildene"
        elif q not in PAIR_NUMERIC_FOLLOWUPS:
            result=_reply("Dette er et avgrenset tallpar. Jeg kan vise de to kildene eller regne ut differansen. Be om en tredje kilde hvis du vil se hele kildegruppen.",[])
            result["dialogue"]={"comparison_context":bound}
            return result
    # Explicit pair-only requests return to the original two-source view.
    context={"comparison_context":base_bound}
    if live.get("scoped_source_reports"):
        reports=live["scoped_source_reports"]
        limits=_pair_limits(live["evidence"],report_group=True)
        if limits is None:
            result=_reply("Jeg mangler en komplett kildeavgrensning og trekker ikke en ny konklusjon.",[])
            result["dialogue"]=context
            return result
        relations=live.get("calendar_relations")
        if relations is not None:
            if q in PAIR_NUMERIC_FOLLOWUPS:
                message="Tidsangivelser er ikke antall registrerte enheter. Jeg beregner ingen tallforskjell eller varighet fra dem. "+calendar_relation_message(relations)
            elif q in REPORT_CAUSE_FOLLOWUPS or q in PAIR_INVESTIGATION_FOLLOWUPS:
                message=calendar_relation_message(relations)+" Undersøk samtidige dokumenter og om kildene beskriver samme hendelse. Ingen årsaksforklaring er bekreftet."
            else:
                message=calendar_relation_message(relations)+" Her er de samme kildeutsagnene og begrensningene."
        elif q in PAIR_NUMERIC_FOLLOWUPS:
            message="Årstallene beskriver forskjellig avgrensede historiske opplysninger. Differansen mellom dem er ikke i seg selv en dokumentert varighet eller en kildekonflikt."
        elif q in REPORT_CAUSE_FOLLOWUPS or q in PAIR_INVESTIGATION_FOLLOWUPS or q in YEAR_SCOPE_FOLLOWUPS:
            message="Ulike avgrensninger er registrert i kildene. Undersøk om de identifiserer samme hendelse, hvilke dokumenter årstallene bygger på og om det finnes samtidige dokumenter. Ingen årsaksforklaring er bekreftet."
        else:
            message="Her er de samme kildeutsagnene med hver sin tids- og hendelsesavgrensning. Jeg kan ikke trekke en felles konklusjon om en bestemt hendelse."
        result=_reply(message,[])
        result["evidence"]=live["evidence"]
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay"}
        result["scoped_source_reports"]=reports
        if relations is not None:
            result["calendar_relations"]=relations
        result["reviewed_source_limits" if len(limits)>2 else "reviewed_pair_limits"]=limits
        result["truth_verified"]=False
        result["canonical_write"]=False
        result["dialogue"]=context
        return result
    if q in REPORT_CAUSE_FOLLOWUPS or q in ATTRIBUTION_FOLLOWUPS:
        reports=live.get("source_report_values")
        if not reports:
            return None
        named=reports[0].get("kind")=="named_attribution"
        if q in ATTRIBUTION_FOLLOWUPS and not named:
            return None
        limits=_pair_limits(live["evidence"],report_group=True)
        if limits is None:
            result=_reply("Jeg har ikke gjennomgått kildebegrensningene for hele grunnlaget. Jeg kan ikke forklare avviket.",[])
            result["dialogue"]=context
            return result
        result=_reply("Kildene navngir ulike utførere. Jeg kan ikke avgjøre hvorfor uten mer dokumentasjon. Undersøk hvem som utformet arbeidet, hvem som faktisk utførte det, samtidige dokumenter, og om kildehistorien viser en senere rettelse." if named else "Ingen av de gjennomgåtte kildene fastslår hvorfor tallene er forskjellige. Avrunding og forskjellige registreringsmåter kan undersøkes, men er ikke dokumenterte forklaringer her. Finn om mulig den opprinnelige registreringen for hver kilde, presis definisjon av målet og eventuelle senere korreksjoner. Først da kan vi sammenligne hvilke personer eller hendelser som faktisk ble telt.",[])
        result["evidence"]=live["evidence"]
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay"}
        result["source_report_values"]=reports
        result["source_report_investigation"]={"status":"unresolved","hypotheses_not_confirmed":True,
                  "evidence_to_seek":(["samtidige dokumenter","rolle og oppgavefordeling","kildehistorikk og eventuelle korreksjoner"] if named else ["opprinnelig registrering","målets definisjon og avgrensning","kildehistorikk og eventuelle korreksjoner"]),
                  "truth_verified":False,"canonical_write":False}
        result["dialogue"]=context
        return result
    if q in PAIR_NUMERIC_FOLLOWUPS and live.get("source_report_values"):
        reports=live["source_report_values"]
        if reports[0].get("kind")=="named_attribution":
            result=_reply("Dette er navngitte utførere, ikke tall. Jeg kan ikke beregne en tallforskjell ut fra dem.",[])
            result["dialogue"]=context
            return result
        if len(reports)>2 and q in {"hvor mye større","hvor mye lavere","hvor mye mindre","hvor mye høyere"}:
            result=_reply("Jeg har flere enn to rapporterte verdier og kan ikke velge hvilke du mener. Jeg kan vise spennet mellom laveste og høyeste rapporterte tall.",[])
            result["dialogue"]=context
            return result
        low=min(reports,key=lambda x:x["value"]);high=max(reports,key=lambda x:x["value"])
        difference=high["value"]-low["value"]
        if len(reports)==2:
            message=f"De rapporterte tallene skiller {difference:,} {low['unit']}. Dette er differansen mellom de to kildetallene, ikke et bevis for hvilket tall som er korrekt eller årsaken til forskjellen."
        else:
            message=f"Spennet mellom laveste rapporterte tall ({low['value']:,}) og høyeste ({high['value']:,}) er {difference:,} {low['unit']}. Det er et spenn i kilderapportene, ikke et bevis for hvilket tall som er korrekt eller årsaken til forskjellen."
        result=_reply(message.replace(","," "),[])
        result["evidence"]=live["evidence"]
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay","numeric_calculation":True}
        result["source_report_values"]=reports
        if len(reports)==2:
            result["source_report_difference"]={"absolute_difference":difference,"unit":low["unit"],"scope":low["scope"],"truth_verified":False,"canonical_write":False}
        else:
            result["source_report_range"]={"min":low["value"],"max":high["value"],"range":difference,
                "unit":low["unit"],"scope":low["scope"],"source_count":len(reports),"truth_verified":False,"canonical_write":False}
        result["dialogue"]=context
        return result
    if q in PAIR_NUMERIC_FOLLOWUPS:
        from semantic_links import numeric_comparison
        proposal=live.get("pending_comparison",{})
        evidence=live.get("evidence",[])
        if selected_evidence is not None:
            evidence=selected_evidence
        elif third_hash and existing_update:
            evidence=evidence+[existing_update["third_evidence"]]
        wanted={h["record_id"] for h in evidence}
        obs=[o for o in proposal.get("numeric_observations",[]) if o["record_id"] in wanted]
        if live.get("status")!="grounded_comparison" or {o["record_id"] for o in obs}!=wanted or len(obs)!=len(evidence):
            result=_reply("Jeg har ikke kildebundne tallverdier med eksplisitt målegrunnlag for alle disse kildene.",[])
            result["dialogue"]={"comparison_context":bound}
            return result
        computed=numeric_comparison(obs)
        titles={h["record_id"]:h["title"] for h in evidence}
        computed["observations"]=[{**o,"title":titles[o["record_id"]]} for o in obs]
        computed["pairs"]=[{**p,"from_title":titles[p["from"]],"to_title":titles[p["to"]]} for p in computed["pairs"]]
        lines=[]
        for p in computed["pairs"]:
            if p["comparable"]:
                lines.append(p["from_title"]+" og "+p["to_title"]+": "+("omtrent " if p["approximate"] else "")+p["absolute_difference"].replace(".",",")+" "+p["unit_label"]+".")
            else:
                lines.append(p["from_title"]+" og "+p["to_title"]+": ulikt målegrunnlag, ingen tallforskjell beregnet.")
        result=_reply("Jeg kan sammenligne de registrerte punktverdiene:\n"+"\n".join(lines)+"\n"+computed["limit"],[])
        result["evidence"]=evidence
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay","numeric_calculation":True,"source_count":len(evidence)}
        result["pending_numeric_comparison"]=computed
        result["truth_verified"]=False
        result["canonical_write"]=False
        result["dialogue"]={"comparison_context":bound}
        return result
    if q in PAIR_UPDATE_FOLLOWUPS or (third_hash and q in SOURCE_FOLLOWUPS):
        proposal=live.get("pending_comparison",{})
        update=proposal.get("evidence_update")
        if live.get("status")!="grounded_comparison" or not update:
            result=_reply("Jeg har ingen tredje, kildebundet fagtekst registrert for akkurat denne sammenligningen.",[])
            result["dialogue"]=context
            return result
        # Replayed pair and the exact frozen third source are server-verified.
        # Keep the two original records and the pending status, never imply
        # a causal conclusion or that this is all relevant evidence.
        third=update["third_evidence"]
        result=_reply("Her er en ytterligere kilde og en redaksjonell vurdering av hva den endrer. De to tidligere kildene bevares. Dette er ikke en uavhengig godkjent konklusjon.",[])
        result["evidence"]=live["evidence"]+[third]
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay","third_source_replayed":True}
        result["pending_evidence_update"]={k:v for k,v in update.items() if k!="third_evidence"}
        result["pending_evidence_update"].update(title=third["title"],relation_id=proposal["id"],status="pending_local_review",approved=False)
        result["truth_verified"]=False
        result["canonical_write"]=False
        result["source_replay_requested"]=q in SOURCE_FOLLOWUPS
        result["dialogue"]={"comparison_context":{**base_bound,"third_source_sha256":fingerprint(third)}}
        return result
    if q in PAIR_EVIDENCE_FOLLOWUPS:
        proposal=live.get("pending_comparison",{})
        assessment=proposal.get("evidence_assessment")
        if live.get("status")!="grounded_comparison" or not assessment:
            result=_reply("Jeg har ikke en eksplisitt kildebundet vurdering av de faktiske resultatene for akkurat dette paret.",[])
            result["dialogue"]=context
            return result
        titles={hit["record_id"]:hit["title"] for hit in live["evidence"]}
        observations=[{**o,"title":titles[o["record_id"]]} for o in assessment["observations"]]
        result=_reply("Her er kildenes registrerte utsagn og en eksplisitt redaksjonell vurdering av forskjellen. Det er ikke en uavhengig godkjent faglig konklusjon.",[])
        result["evidence"]=live["evidence"]
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay"}
        result["pending_evidence_assessment"]={**assessment,"observations":observations,"relation_id":proposal["id"],"status":"pending_local_review","approved":False}
        result["truth_verified"]=False
        result["canonical_write"]=False
        result["dialogue"]=context
        return result
    if q in PAIR_INVESTIGATION_FOLLOWUPS:
        proposal=live.get("pending_comparison",{})
        investigation=proposal.get("investigation")
        if live.get("status")!="grounded_comparison" or not investigation:
            result=_reply("Jeg har ikke et kildebundet redaksjonelt forslag til alternative forklaringer for akkurat denne sammenligningen.",[])
            result["dialogue"]=context
            return result
        result=_reply("Her er et konkret, hypotetisk undersøkelsesopplegg basert på de to fagnotatene. Det er et redaksjonelt forslag til vurdering, ikke en bekreftet forklaring.",[])
        result["evidence"]=live["evidence"]
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay"}
        result["pending_investigation"]={**investigation,"relation_id":proposal["id"],"status":"pending_local_review","approved":False}
        result["truth_verified"]=False
        result["canonical_write"]=False
        result["dialogue"]=context
        return result
    if q in PAIR_LIMIT_FOLLOWUPS:
        reports=live.get("source_report_values")
        limits=_pair_limits(live["evidence"],report_group=bool(reports)) if live.get("status")=="grounded_comparison" or reports else None
        if limits is None:
            result=_reply("Jeg har ikke en komplett gjennomgått begrensning for hver kilde og kan ikke sammenfatte dem." if len(live["evidence"])>2 else "Jeg har ikke to eksplisitt gjennomgåtte kildebegrensninger og kan derfor ikke sammenfatte dem som et par.",[])
            result["dialogue"]=context
            return result
        result=_reply(("Fagnotatene avgrenser ulike påstander:" if len(limits)>2 else "De to fagnotatene avgrenser ulike påstander:")+"\n"+"\n".join(
            x["title"]+": "+x["limit"] for x in limits)+
            "\nDisse avgrensningene gir ikke i seg selv grunnlag for en ny felles konklusjon.",[])
        result["evidence"]=live["evidence"]
        result["answer_audit"]={**live["answer_audit"],"kind":"source_replay"}
        result["reviewed_source_limits" if len(limits)>2 else "reviewed_pair_limits"]=limits
        result["canonical_write"]=False
        result["truth_verified"]=False
        result["dialogue"]=context
        return result
    if live.get("source_report_values"):
        message=("Dette er de samme kildeoppføringene med ulike navngitte utførere. Jeg har ikke fastslått hvem som faktisk utførte arbeidet." if live["source_report_values"][0].get("kind")=="named_attribution" else "Dette er de samme kildeoppføringene med forskjellige rapporterte tall. Jeg kan ikke avgjøre om forskjellen skyldes avrunding, registreringsmåte eller noe annet uten mer dokumentasjon.")
    elif live.get("status")=="grounded_conflict":
        message="Dette er de samme to kildeoppføringene med motsatte utsagn. Jeg har ikke grunnlag for å avgjøre hvilken som er riktig."
    elif q in SOURCE_FOLLOWUPS:
        message=("Dette er de samme to fagkildene. Jeg kan ikke bekrefte forfatterskapet ut fra utdragene."
                 if q=="hvem sier det" else "Dette er de samme to kildeutdragene jeg brukte.")
    elif live.get("pending_comparison") and q in DESCRIPTION_FOLLOWUPS.union({"hva er forskjellen","hva skiller dem","hva henger dette sammen med","hva henger det sammen med"}):
        message="Her er det samme kildebundne forslaget til faglig forbindelse. Jeg har ikke utledet eller godkjent en ny påstand."
    elif live.get("reviewed_contrast") and q in DESCRIPTION_FOLLOWUPS.union({"hva er forskjellen","hva skiller dem"}):
        message="Her er den samme gjennomgåtte kontrasten mellom de to demokildene; jeg har ikke utledet et nytt svar."
    else:
        message="Jeg kan ikke utlede en sikker tilleggspåstand fra disse to kildene alene."
    result=_reply(message,[])
    result["evidence"]=live["evidence"]
    result["answer_audit"]={**live["answer_audit"],"kind":"source_replay"}
    if live.get("source_report_values"):
        result["source_report_values"]=live["source_report_values"]
    elif live.get("status")=="grounded_conflict":
        result["source_polarities"]=live["source_polarities"]
    if live.get("reviewed_contrast"):
        result["reviewed_contrast"]=live["reviewed_contrast"]
    if live.get("pending_comparison"):
        result["pending_comparison"]=live["pending_comparison"]
        result["truth_verified"]=False
        result["canonical_write"]=False
        result["source_replay_requested"]=q in SOURCE_FOLLOWUPS
    result["dialogue"]=context
    return result


def _candidate_identity(hit):
    """Candidate and extracted evidence differ in ranking metadata, not source."""
    return fingerprint({k:hit[k] for k in ("record_id","title","kind","quote","citations")})


def _candidate_context(question,topic,result):
    hits=result.get("evidence",[])
    if (result.get("status")!="sources_found" or result.get("answer") is not None
            or result.get("answer_audit",{}).get("local_retrieval_only") is not True
            or not 1<=len(hits)<=3
            or any(h.get("kind")!="subject" or not 1<=len(h.get("title",""))<=160
                   or not h.get("citations") or not all(c.get("origin",{}).get("local_editorial_summary",{}).get("reviewed_paragraph") is True for c in h["citations"]) for h in hits)):
        return None
    return {"question":question,"topic":topic or "","evidence_sha256":[_candidate_identity(h) for h in hits]}


def _candidate_choice(follow):
    # Explicit choice only; "ja", "hvorfor" and a new subject must never
    # implicitly promote a retrieved candidate into a verified answer.
    m=re.fullmatch(r"(?:forklar |velg |jeg mener |jeg mente )?(?:den |det |emne |emnet |nummer |nr\. ?|kilde )?(første|andre|tredje|[123])(?: emnet| kilden)?",follow)
    if not m:return None
    return {"første":0,"andre":1,"tredje":2,"1":0,"2":1,"3":2}[m[1]]


def _choose_local_candidate(question,context,topic,search):
    if set(context)!={"candidate_context"}:
        raise DialogueError("Invalid candidate context")
    prior=context["candidate_context"]
    if (not isinstance(prior,dict) or set(prior)!={"question","topic","evidence_sha256"}
            or not isinstance(prior["question"],str) or not 1<=len(prior["question"])<=2000
            or not isinstance(prior["topic"],str) or len(prior["topic"])>160
            or not isinstance(prior["evidence_sha256"],list) or not 1<=len(prior["evidence_sha256"])<=3
            or any(not isinstance(x,str) or not re.fullmatch(r"[a-f0-9]{64}",x) for x in prior["evidence_sha256"])):
        raise DialogueError("Invalid candidate context")
    follow=_followup(question)
    choice=_candidate_choice(follow)
    ambiguous=follow in SOURCE_FOLLOWUPS|DESCRIPTION_FOLLOWUPS|MECHANISM_FOLLOWUPS|LIMIT_FOLLOWUPS|{"ja","det"}
    if choice is None and not ambiguous:
        return None
    if (topic or "")!=prior["topic"]:
        return _reply("Emneavgrensningen har endret seg. Still fagspørsmålet på nytt.",[])
    live=search(prior["question"],prior["topic"] or None)
    if _candidate_context(prior["question"],prior["topic"],live)!=prior:
        return _reply("Jeg finner ikke igjen den samme listen. Still fagspørsmålet på nytt.",[])
    hits=live["evidence"]
    if ambiguous:
        result=_reply("Hvilket av de mulige emnene mener du? Velg et nummer eller skriv emnets navn.",[])
        result["dialogue"]=context
        return result
    if choice>=len(hits):
        live["dialogue"]=context
        live["message"]="Velg et nummer blant emnene som faktisk er vist."
        return live
    selected=hits[choice]
    query="Forklar "+selected["title"]
    described=search(query,prior["topic"] or None)
    found=described.get("evidence",[])
    bound=_grounded_context(query,described)
    if (not bound or len(found)!=1 or _candidate_identity(found[0])!=_candidate_identity(selected)):
        return _reply("Jeg kan ikke bekrefte en entydig forklaring for det valgte emnet.",[])
    described["dialogue"]={"title":selected["title"],"grounded_context":bound}
    described["message"]="Du valgte dette emnet. Her er den gjennomgåtte faglige forklaringen, ikke en bekreftelse på alle premissene i det opprinnelige spørsmålet."
    return described


# A small, explicit conversational reference form. The target is not an
# arbitrary topic guess: it must resolve to an audited existing linked source.
ANCHOR_COMPARISON = re.compile(
    r"(?:sammenlign (?:dette|det|denne kilden|denne fagteksten) med|"
    r"hvordan skiller (?:dette|det|denne kilden) seg fra|"
    r"hva er forskjellen (?:på|mellom) (?:dette|det|denne kilden) og) "
    r"(?:«([^«»<>?]{1,120})»|([^«»<>?]{1,120}))\??", re.IGNORECASE)


def _replay_resolved_pair(question, proposal, search, pending, anchored_hit=None):
    if not proposal or pending is None:
        return None
    exact = proposal["exact_question"]
    live = _with_pending_comparison(search(exact, None), pending)
    hits = live.get("evidence", [])
    relation = live.get("pending_comparison", {})
    if (live.get("status") != "grounded_comparison"
            or [h.get("record_id") for h in hits] != proposal["record_ids"]
            or relation.get("id") != proposal["link_id"]
            or anchored_hit is not None and fingerprint(hits[0]) != fingerprint(anchored_hit)):
        return None
    bound = _comparison_context(exact, live, None)
    if bound is None or "pending_relation_sha256" not in bound:
        return None
    # Expose the resolved headings so the user can tell exactly which
    # meaning was selected. The existing relation remains pending review.
    live["question"] = question
    live["dialogue"] = {"comparison_context": bound}
    live["message"] = (f"Jeg sammenligner «{proposal['titles'][0]}» og «{proposal['titles'][1]}». "
                       +relation["rationale"]+" Dette er et kildebundet redaksjonelt forslag, ikke en faglig godkjent konklusjon.")
    return live


def _reviewed_cross_fact_followup(question,title,bound,topic,search):
    """Replay an existing reviewed note's explicit cross-fact question binding.

    A client cannot provide a target, alias, citation, or entity. Resolve the
    expanded question through the existing audited exact-question selector.
    Unreviewed pronouns, ambiguous candidates, and foreign claim IDs fail closed.
    """
    if not bound or (topic and topic.casefold()!=title.casefold()):
        return None
    key=reviewed_question_key(question)
    if key is None:
        return None
    live=_replay_bound_source(bound,title,search)
    if live is None:
        return None
    if live.get("answer_audit",{}).get("local_retrieval_only") is not True:
        return None
    sources=live["evidence"][0].get("citations",[])
    entries=[]
    for ref in sources:
        note=ref.get("origin",{}).get("local_editorial_summary",{})
        choices=note.get("reviewed_followups",[])
        matches=[x for x in choices if reviewed_question_key(x["question"])==key]
        entries.append(matches)
    if not any(entries):
        return None
    def refused():
        return _source_replay_response(title,bound,live,
            "Jeg finner ikke én entydig gjennomgått kilde til oppfølgingsspørsmålet. Still det med fullt navn.")
    if any(len(x)!=1 for x in entries):
        return refused()
    mapping=entries[0][0]
    if any(x[0]!=mapping for x in entries):
        return refused()
    expanded=mapping["expanded_question"];target=mapping["target_fact_id"]
    result=search(expanded,None)
    hits=result.get("evidence",[])
    new_bound=_grounded_context(expanded,result)
    if (not new_bound or result.get("grounded",{}).get("method")!=REVIEWED_QUESTION_SELECTOR
            or result.get("answer_audit",{}).get("local_retrieval_only") is not True or len(hits)!=1
            or hits[0]["record_id"]==bound["record_id"]):
        return refused()
    refs=hits[0].get("citations",[])
    if not refs or any(ref.get("origin",{}).get("local_editorial_summary",{}).get("source_claim_reference")!=target
                       for ref in refs):
        return refused()
    result["contextual_question"]={"original":question,"resolved":expanded,"prior_record_id":bound["record_id"]}
    result["message"]="Jeg knytter spørsmålet til den gjennomgåtte forbindelsen: "+expanded
    result["dialogue"]={"title":hits[0]["title"],"grounded_context":new_bound}
    return result


def _local_retrieval_dialogue(question,context,topic,search,local_source_connections=None,local_pending_connections=None,local_pending_comparison=None,local_pending_pair_query=None):
    """Existing verified extraction/replay only; no synthetic exercises or model.

    Client context never supplies evidence. Only a fresh audited replay of the
    exact prior source or pair is eligible for an elliptical follow-up.
    """
    if not isinstance(context,dict):
        raise DialogueError("Invalid local retrieval dialogue")
    follow=_followup(question)
    if "candidate_context" in context:
        chosen=_choose_local_candidate(question,context,topic,search)
        if chosen is not None:return chosen
        context={}
    if "comparison_context" in context:
        if not isinstance(context["comparison_context"],dict) or "contrast_sha256" in context["comparison_context"]:
            raise DialogueError("No unreviewed contrast bundle in local-only dialogue")
        result=_comparison_followup(question,context,topic,False,search,None,local_pending_comparison)
        if result is not None: return result
        context={}
    if context and set(context)!={"title","grounded_context"}:
        raise DialogueError("Local retrieval accepts only verified source context")
    title=context.get("title");bound=context.get("grounded_context")
    if context:
        if not isinstance(title,str) or not title or len(title)>160:
            raise DialogueError("Invalid local source title")
        _validate_grounded_context(bound,local_reviewed_question=True)
    anchor_request = ANCHOR_COMPARISON.fullmatch(" ".join(question.split()))
    if anchor_request:
        if (not bound or local_pending_pair_query is None or local_pending_comparison is None
                or topic and topic.casefold() != title.casefold()):
            return _reply("Still et konkret fagspørsmål før du sammenligner med «dette».", [])
        live = _replay_bound_source(bound, title, search)
        if live is None:
            return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.", [])
        target = (anchor_request.group(1) or anchor_request.group(2)).strip()
        proposal = local_pending_pair_query(None, target, bound["record_id"])
        pair = _replay_resolved_pair(question, proposal, search, local_pending_comparison, live["evidence"][0])
        if pair is not None:
            return pair
        return _source_replay_response(title, bound, live,
            "Jeg finner ikke én entydig, registrert faglig forbindelse til det du navnga. Bruk en mer presis tittel.")
    if follow in {"nytt tema","ny påstand"}:
        return _reply("Still et nytt fagspørsmål.",[])
    if PURPOSE_FOLLOWUP.fullmatch(follow):
        return _purpose_followup(title,topic,[],bound,False,search)
    if follow in {"vis andre notater fra samme kilde","hva mer fra samme kilde","har du mer fra samme kilde","mer fra samme kilde"}:
        if not bound or local_source_connections is None or (topic and topic.casefold()!=title.casefold()):
            return _reply("Still et konkret fagspørsmål først.",[])
        live=_replay_bound_source(bound,title,search)
        if live is None:
            return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.",[])
        navigation=local_source_connections(bound["record_id"])
        items=navigation["knowledge_connections"]["items"]
        result=_reply("Her er andre gjennomgåtte notater fra akkurat samme kilde og kildeversjon. Dette viser felles kildegrunnlag, ikke en bevist faglig sammenheng."
                      if items else "Det finnes ingen andre gjennomgåtte notater fra akkurat denne kilden og kildeversjonen.",[])
        result.update(navigation)
        if items:
            # Show original anchor plus the related evidence; retain replay context.
            result["evidence"]=live["evidence"]+result["evidence"]
        result["dialogue"]={"title":title,"grounded_context":bound}
        return result
    if follow in {"vis foreslåtte faglige forbindelser","vis forbindelser til vurdering"}:
        if not bound or local_pending_connections is None or (topic and topic.casefold()!=title.casefold()):
            return _reply("Jeg trenger et konkret fagspørsmål og en eksplisitt lokal forslagsliste.",[])
        live=_replay_bound_source(bound,title,search)
        if live is None:
            return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.",[])
        navigation=local_pending_connections(bound["record_id"])
        items=navigation["knowledge_connections"]["items"]
        result=_reply("Her er redaksjonelle forslag til forbindelser, bundet til de viste fagtekstene. De er ikke faglig godkjent eller et nytt sikkert svar."
                      if items else "Ingen registrerte forslag til forbindelser for dette emnet.",[])
        result.update(navigation)
        if items:result["evidence"]=live["evidence"]+result["evidence"]
        result["dialogue"]={"title":title,"grounded_context":bound}
        return result
    if follow in LIMIT_FOLLOWUPS:
        if not bound or (topic and topic.casefold()!=title.casefold()):
            return _reply("Still et konkret fagspørsmål først.",[])
        live=_replay_bound_source(bound,title,search)
        if live is None:
            return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.",[])
        query=f"Hva er begrensningen ved «{title}»?"
        result=search(query,title)
        hits=result.get("evidence",[])
        if (result.get("status")=="grounded_answer" and result.get("grounded",{}).get("method")==LIMIT_SELECTOR
                and len(hits)==1 and fingerprint(hits[0])==bound["evidence_sha256"]
                and _grounded_context(query,result) is not None):
            result["dialogue"]={"title":title,"grounded_context":bound}
            return result
        return _source_replay_response(title,bound,live,"Jeg finner ingen særskilt gjennomgått avgrensning i det samme notatet. Jeg viser kildegrunnlaget uten å gjette.")
    if follow in SOURCE_FOLLOWUPS|DESCRIPTION_FOLLOWUPS|MECHANISM_FOLLOWUPS:
        if not bound or (topic and topic.casefold()!=title.casefold()):
            return _reply("Still et konkret fagspørsmål først.",[])
        live=_replay_bound_source(bound,title,search)
        if live is None:
            return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.",[])
        if follow in SOURCE_FOLLOWUPS:
            message=("Jeg kan ikke bekrefte forfatterskapet ut fra utdraget." if follow=="hvem sier det" else
                     "Dette er det samme kildebelegget jeg brukte.")
            return _source_replay_response(title,bound,live,message)
        described=search("Forklar "+title,title)
        found=described.get("evidence",[])
        same=(described.get("status")=="grounded_answer" and len(found)==1
              and found[0].get("title")==title and fingerprint(found[0])==bound["evidence_sha256"])
        if same and follow in DESCRIPTION_FOLLOWUPS:
            described["message"]="Dette er beskrivelsen i den samme fagkilden."
            described["dialogue"]={"title":title,"grounded_context":_grounded_context("Forklar "+title,described)}
            if described["dialogue"]["grounded_context"] is not None:return described
        if same and follow in MECHANISM_FOLLOWUPS:
            query=mechanism_question_from_topic(title,found[0]["quote"])
            if query:
                related=search(query,title);hits=related.get("evidence",[])
                new_bound=_grounded_context(query,related)
                if new_bound and len(hits)==1 and fingerprint(hits[0])==bound["evidence_sha256"]:
                    related["message"]="Kilden beskriver denne uttrykkelige mekanismen, ikke en full årsaksforklaring."
                    related["dialogue"]={"title":title,"grounded_context":new_bound}
                    return related
        return _source_replay_response(title,bound,live,"Den samme kilden gir ikke et sikkert nytt svar på dette. Jeg viser belegg, ikke en oppdiktet slutning.")
    if bound:
        related=_reviewed_cross_fact_followup(question,title,bound,topic,search)
        if related is not None:return related
    result=_with_pending_comparison(search(question,topic),local_pending_comparison)
    # A failed exact-title lookup may be resolved via two unambiguous
    # literal title fragments in an existing validated relation.
    args = comparison_query(question)
    if (not topic and args and local_pending_pair_query is not None
            and result.get("status") not in ("grounded_answer", "grounded_comparison", "grounded_conflict", "grounded_scoped_reports")):
        proposal = local_pending_pair_query(*args)
        pair = _replay_resolved_pair(question, proposal, search, local_pending_comparison)
        if pair is not None:
            return pair
    result["dialogue"]={}
    pair=_comparison_context(question,result,topic)
    if pair:result["dialogue"]={"comparison_context":pair}
    else:
        bound=_grounded_context(question,result)
        if bound:
            title=result["evidence"][0]["title"]
            if len(title)<=160:result["dialogue"]={"title":title,"grounded_context":bound}
        elif candidates:=_candidate_context(question,topic,result):
            result["dialogue"]={"candidate_context":candidates}
            count=len(candidates["evidence_sha256"])
            result["message"]+=(" Svar gjerne «den første»." if count==1 else
                                 " Svar gjerne «den første» eller «den andre»." if count==2 else
                                 " Svar gjerne «den første», «den andre» eller «den tredje».")
    return result


def respond(question, context, topic, draft, predict, budget, search, connections=None, insight=None, contrast=None, *, source_only=False, local_source_connections=None, local_pending_connections=None, local_pending_comparison=None, local_pending_pair_query=None):
    if source_only:
        if draft or predict is not None or budget is not None or insight is not None or contrast is not None or connections is not None:
            raise DialogueError("Local source dialogue cannot use model, demo or unreviewed graph")
        result=_local_retrieval_dialogue(question,context,topic,search,local_source_connections,local_pending_connections,local_pending_comparison,local_pending_pair_query)
        if result.get("dialogue")=={"turns":[]}:
            result["dialogue"]={}
        return result
    if isinstance(context,dict) and "comparison_context" in context:
        replay=_comparison_followup(question,context,topic,draft,search,contrast)
        if replay is not None:
            return replay
        context={}
    insight_mode = None
    if isinstance(context,dict) and "insight_mode" in context:
        if set(context)!={"insight_mode"} or context["insight_mode"] not in ("dialectical","cross_domain","repeat"):
            raise DialogueError("Invalid insight dialogue state")
        insight_mode = context["insight_mode"]
        context = {}
    # Full utterance recognition only. The bridge receives fixed enums, never
    # arbitrary chat text, titles, observations or memory state.
    q_insight = _followup(question)
    starts = {"vis en innsikt":"dialectical","vis et eksempel på en innsikt":"dialectical",
              "vis en tverrfaglig innsikt":"cross_domain","vis en gjentatt observasjon":"repeat"}
    follows = {"hva bygger innsikten på":"sources","hva bygger du det på":"sources",
               "vis kilden":"sources","hva er kilden":"sources","hvem sier det":"sources",
               "hva er usikkert":"limits","hva kan utfordre innsikten":"limits",
               "hva bør vi teste":"test","hvordan kan vi teste det":"test"}
    request = (starts[q_insight],"start") if q_insight in starts else (
        (insight_mode,follows[q_insight]) if insight_mode and q_insight in follows else None)
    if request:
        if not isinstance(context,dict) or set(context)-{"turns","title","cause_text","parked","connection_mode","grounded_context","exercise","observations"}:
            raise DialogueError("Invalid dialogue state")
        if topic:
            return _reply("Tøm emnefeltet før du åpner en syntetisk innsiktsøvelse.", [])
        if draft:
            result=_reply("Slå av eksperimentell modelltekst for å åpne innsiktsøvelsen.",[])
            if insight_mode:
                result["dialogue"]={"insight_mode":insight_mode}
            return result
        if insight is None:
            return _reply("Den eksisterende innsiktsdemoen er ikke aktivert i denne samtalen.",[])
        return insight(*request)
    if q_insight in {"avslutt innsiktsøvelse","nytt tema"} and insight_mode:
        return _reply("Innsiktsøvelsen er avsluttet.",[])
    if isinstance(context,dict) and "exercise" in context:
        from academy_context_129 import ask as exercise_ask
        if set(context) - {"exercise","observations"}:
            raise DialogueError("Mixed dialogue state")
        sources = context.get("observations",[])
        if not isinstance(sources,list) or len(sources)>8:
            raise DialogueError("Invalid exercise observations")
        parsed_sources = [_parse(s) for s in sources]
        if len(set(parsed_sources)) != len(sources):
            raise DialogueError("Duplicate exercise observations")
        try:
            lines, message, entry = exercise_ask(context["exercise"],question)
        except ValueError as exc:
            raise DialogueError("Invalid exercise") from exc
        if _followup(question) == "start personøvelse" and not topic:
            return _start_exercise()
        if _followup(question) in {"avslutt øvelse", "nytt tema", "ny påstand"}:
            return _reply("Øvelsen er avsluttet.", [])
        if topic:
            return _reply("Øvelsen er avsluttet. Still emnespørsmålet på nytt.", [])
        if question.strip().lower().startswith("kilde "):
            try:
                observation = _parse(question)
            except DialogueError:
                message = HELP
            else:
                if observation in parsed_sources:
                    message = "Denne observasjonen er allerede med."
                elif len(sources)==8:
                    message = "Øvelsen har allerede åtte observasjoner."
                else:
                    sources = sources+[question.strip()]
                    message = "Observasjonen er registrert. Spør for eksempel «Hva mener Oda?»."
        result = _reply(message, [])
        result["dialogue"] = {"exercise":lines}
        if sources:
            result["dialogue"]["observations"] = sources
        if entry:
            result["exercise_source"] = dict(number=entry.number,previous=entry.previous,
                                             subject=entry.person,field=entry.field,quote=entry.source)
            if entry.field == "mener" and sources:
                from academy_context_129 import replay
                history,_ = replay(lines)
                previous = history[(entry.person,entry.field)][-1].number != entry.number
                verb = "mente opprinnelig" if previous else "mener"
                result["message"] = f"{entry.person} {verb} at {entry.value} (utsagn {entry.number})."
                _compare_opinion(result,entry,sources,draft,predict,budget)
        return result
    if not isinstance(context, dict) or set(context) - {"turns", "title", "cause_text", "parked", "connection_mode", "grounded_context"}:
        raise DialogueError("Invalid dialogue")
    turns, title = context.get("turns", []), context.get("title")
    if (not isinstance(turns, list) or len(turns) > 8 or (title is not None and
            (not isinstance(title, str) or not title or len(title) > 160 or turns))):
        raise DialogueError("Invalid dialogue state")
    connection_mode = context.get("connection_mode")
    if ("connection_mode" in context and (connection_mode not in ("related","plan")
            or not title or turns or "cause_text" in context or "parked" in context)):
        raise DialogueError("Invalid knowledge connection context")
    bound=context.get("grounded_context")
    if "grounded_context" in context:
        if not title or turns or "cause_text" in context or "parked" in context:
            raise DialogueError("Mixed grounded dialogue state")
        _validate_grounded_context(bound)
    parsed = [_parse(t) for t in turns]
    if len({p[3::2] for p in parsed}) > 1:
        raise DialogueError("Mixed observations")
    from academy_paragraph_133 import assess_text
    prior = context.get("cause_text")
    if "cause_text" in context:
        if not isinstance(prior, str) or len(prior) > 1600:
            raise DialogueError("Invalid cause history")
        old, _ = assess_text(prior)
        if old.get("exercise") != "årsak" or not old["parts"]:
            raise DialogueError("Invalid cause history")

    parked = context.get("parked", {})
    if not isinstance(parked, dict) or len(parked) + int(bool(prior)) > 6:
        raise DialogueError("Invalid cause cases")
    statuses = {old["venue"]:old["status"]} if prior else {}
    for venue, saved in parked.items():
        if not isinstance(saved, str) or len(saved) > 1600 or venue in statuses:
            raise DialogueError("Invalid parked case")
        case, _ = assess_text(saved)
        if (case.get("exercise") != "årsak" or case["venue"] != venue or not case["parts"]):
            raise DialogueError("Mismatched parked case")
        statuses[venue] = case["status"]

    def activate(venue, text):
        others = dict(parked)
        others.pop(venue, None)
        if prior and old["venue"] != venue:
            others[old["venue"]] = prior
        state = dict(context, cause_text=text)
        leaving_connection=state.pop("connection_mode",None)
        leaving_grounded=state.pop("grounded_context",None)
        if leaving_connection or leaving_grounded:
            state.pop("title",None)
        state.pop("parked", None)
        if others:
            state["parked"] = others
        return state

    def notice(message):
        reply = _reply(message, turns)
        reply["dialogue"] = context
        return reply

    command, sep, body = question.strip().partition(":")
    command = command.casefold()
    if command == "vis saker" and not sep:
        lines = [f"{v.capitalize()} ({status})" + (" – aktiv" if prior and v == old["venue"] else "")
                 for v,status in sorted(statuses.items())]
        return notice(". ".join(lines) + ". Velg med «Bytt sak: hallen»." if lines else "Ingen åpne saker.")
    if command == "bytt sak" and sep:
        venue = body.strip().casefold()
        if venue not in statuses:
            return notice("Fant ingen slik sak. Skriv «Vis saker».")
        saved = parked.get(venue, prior)
        case,message = assess_text(saved)
        reply = notice(f"Aktiv sak er {venue}. " + message)
        reply.update(dialogue=activate(venue, saved), paragraph=case)
        return reply
    if command == "avslutt årsakssak" and not sep:
        if not prior:
            return notice("Ingen aktiv sak. Skriv «Vis saker».")
        reply = notice("Årsakssaken er avsluttet." + (" Skriv «Vis saker» for å velge en annen." if parked else ""))
        reply["dialogue"] = {k:v for k,v in context.items() if k != "cause_text"}
        return reply
    if sep and command in {"vurder tekst", "ny opplysning"} and not topic:
        adding = command == "ny opplysning"
        text = body.strip()
        if adding:
            if not prior:
                return notice("Start med «Vurder tekst: Hvorfor stengte hallen?» og et utsagn.")
            text = prior.rstrip(".; ") + ". " + text
        assessment,message = assess_text(text)
        if adding:
            count = len(old["parts"])
            added = assessment["parts"][count:]
            if not added or any(p["kind"] in {"annen","ukjent"} for p in added):
                return notice("Ingen endring. Bruk korte utsagn om samme sted og samme stenging. "
                              "Grensen er tolv utsagn og 1600 tegn totalt.")
            before = old["status"]
            after = assessment["status"]
            summary = (f"Samlet vurdering går fra «{before}» til «{after}»."
                       if before != after else f"Samlet vurdering er fortsatt «{after}».")
            assessment["update"] = dict(previous=before, first_new_index=count)
            message = summary + " " + message
        result = notice(message)
        result["paragraph"] = assessment
        if assessment.get("exercise") == "årsak" and assessment["parts"]:
            venue = assessment["venue"]
            if not adding and venue in parked:
                return notice(f"Saken om {venue} finnes allerede. Velg «Bytt sak: {venue}» og bruk «Ny opplysning» eller avslutt saken først.")
            result["dialogue"] = activate(venue, text)
            if result["dialogue"].get("parked"):
                result["message"] += f" Aktiv sak er {venue}. Skriv «Vis saker» for oversikt."
            result["message"] += " Fortsett med «Ny opplysning:» eller skriv «Avslutt årsakssak»."
        elif prior:
            result["message"] += f" Saken om {old['venue']} er fortsatt aktiv."
        return result
    q = _followup(question)
    if q == "start personøvelse" and not topic:
        return _start_exercise()
    if q in {"ny påstand", "nytt tema"}:
        return _reply("Vi begynner på nytt. " + HELP, [])
    if q.startswith("kilde "):
        if topic:
            return _reply("Tøm emnefeltet før du sammenligner observasjoner.", [])
        if not STATEMENT.fullmatch(question.strip().lower()):
            return _reply(HELP, turns)
        row = _parse(question)
        if parsed and row[3::2] != parsed[0][3::2]:
            prior, fresh = parsed[0], row
            differences=[]
            if prior[3]!=fresh[3]:
                differences.append(f"det gjelder «{fresh[3]}», ikke «{prior[3]}»")
            if prior[5]!=fresh[5]:
                differences.append(f"egenskapen er «{fresh[5]}», ikke «{prior[5]}»")
            return _reply("Dette gjelder en annen påstand: " + " og ".join(differences) +
                          ". Det er ikke direkte motbelegg for den første. Skriv «Ny påstand» for å vurdere den separat.",turns)
        if row not in parsed:
            if len(turns) == 8:
                return _reply("Åtte observasjoner er lagret i fanen. Skriv «Ny påstand» for å starte på nytt.", turns)
            turns = turns + [question.strip()]
        return _review(turns, draft, predict, budget)
    if q in {"hva henger dette sammen med", "hva henger det sammen med",
             "hvilke begreper henger sammen med dette", "hvilke emner er knyttet til dette",
             "vis kunnskapsforbindelsene", "hva bør jeg lære først"}:
        if not title or turns or prior or parked or (topic and topic.casefold() != title.casefold()):
            return _reply("Hvilket emne mener du? Still et konkret fagspørsmål først.", turns)
        if draft:
            result = _reply("Slå av eksperimentell modelltekst for å undersøke kunnskapsforbindelser.", [])
            result["dialogue"] = {"title":title,**({"grounded_context":bound} if bound else {})}
            return result
        if connections is None:
            return _reply("Kunnskapsforbindelser er ikke aktivert i denne samtalen.", [])
        return _connections_for_source(title,q=="hva bør jeg lære først",bound,search,connections)
    if PURPOSE_FOLLOWUP.fullmatch(q):
        return _purpose_followup(title,topic,turns,bound,draft,search)
    if PLACE_FOLLOWUP.fullmatch(q):
        if draft:
            result = _reply("Slå av eksperimentell modelltekst for denne kildeoppfølgingen.", turns)
            if title and not turns:
                result["dialogue"] = {"title": title}
            return result
        return _place_followup(title, topic, turns, search)
    if connection_mode and q in {"hva bygger du det på","hva er kilden","vis kilden","hvem sier det"}:
        if (topic and topic.casefold()!=title.casefold()) or connections is None:
            return _reply("Hvilket emne mener du? Still et konkret fagspørsmål.", [])
        if draft:
            result=_reply("Slå av eksperimentell modelltekst for å se kildegrunnlaget.", [])
            result["dialogue"]={"title":title,"connection_mode":connection_mode,
                                **({"grounded_context":bound} if bound else {})}
            return result
        result=_connections_for_source(title,connection_mode=="plan",bound,search,connections)
        if result["evidence"]:
            result["message"]="Her er kildegrunnlaget for de registrerte demoforbindelsene. " + result["message"]
        return result
    if q in SOURCE_FOLLOWUPS and bound and not turns and (not topic or topic.casefold()==title.casefold()):
        if draft:
            result=_reply("Slå av eksperimentell modelltekst for å se det samme kildegrunnlaget.",[])
            result["dialogue"]=context
            return result
        live=_replay_bound_source(bound,title,search)
        if live is None:
            return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.",[])
        message=(f"Jeg fant «{title}», men kan ikke bekrefte hvem som skrev teksten." if q=="hvem sier det"
                 else f"Dette er det samme kildebelegget jeg brukte for «{title}».")
        return _source_replay_response(title,bound,live,message)
    if q in DESCRIPTION_FOLLOWUPS.union(MECHANISM_FOLLOWUPS) and title and not turns and not prior and not parked and (
            not topic or topic.casefold()==title.casefold()):
        if draft:
            result=_reply("Slå av eksperimentell modelltekst for en kildebelagt emneoppfølging.",[])
            result["dialogue"]=context
            return result
        live=_replay_bound_source(bound,title,search) if bound else None
        if bound and live is None:
            return _reply("Jeg finner ikke igjen det samme kildegrunnlaget. Still fagspørsmålet på nytt.",[])
        described=search("Forklar "+title,title)
        found=described.get("evidence",[])
        if (described.get("status")=="grounded_answer" and len(found)==1
                and found[0].get("title")==title
                and found[0].get("kind") in ("subject","writing")
                and (not bound or fingerprint(found[0])==bound["evidence_sha256"])):
            if q in MECHANISM_FOLLOWUPS:
                query=mechanism_question_from_topic(title,found[0]["quote"])
                if query:
                    related=search(query,title)
                    matched=related.get("evidence",[])
                    if (related.get("status")=="grounded_answer" and len(matched)==1
                            and fingerprint(matched[0])==fingerprint(found[0])):
                        related["message"]="Kilden beskriver denne uttrykkelige mekanismen, ikke en full årsaksforklaring."
                        new_bound=_grounded_context(query,related)
                        related["dialogue"]={"title":title,**({"grounded_context":new_bound} if new_bound else {})}
                        return related
                # Fall back to the ordinary source display, not an answer about
                # why something happens when the source does not establish it.
            else:
                described["message"]="Dette er den konkrete beskrivelsen vi har i den samme fagkilden."
                new_bound=_grounded_context("Forklar "+title,described)
                described["dialogue"]={"title":title,**({"grounded_context":new_bound} if new_bound else {})}
                return described
        if bound:
            message=(f"Kilden «{title}» gir ikke en entydig uttrykkelig forklaring på mekanismen."
                     if q in MECHANISM_FOLLOWUPS else
                     f"Jeg har ikke en entydig, mer utfyllende beskrivelse i den samme kilden «{title}».")
            return _source_replay_response(title,bound,live,message)
    if q in FOLLOW:
        if turns and not topic:
            return _review(turns, draft, predict, budget, q)
        if q in {"hva endret seg", "hvilke regler falt bort", "hva bør vi teste", "hva bør vi undersøke"}:
            return _reply(HELP, [])
        if not title or (topic and topic.casefold() != title.casefold()):
            return _reply("Hvilket emne mener du? Skriv et konkret spørsmål.", [])
        if not re.search(r"[a-zæøå0-9]", title.lower()):
            raise DialogueError("Invalid title")
        result = search(title, title)
        if not result["evidence"] or any(h["title"] != title for h in result["evidence"]):
            return _reply("Jeg finner ikke den forrige kilden. Still spørsmålet på nytt.", [])
        result["message"] = f"Jeg bygger på «{title}». Utdraget nedenfor viser hva kilden sier."
        if q == "hvem sier det":
            result["message"] = f"Jeg fant «{title}», men kan ikke bekrefte hvem som skrev teksten."
        elif q in MECHANISM_FOLLOWUPS:
            result["message"] = f"Jeg fant kilden «{title}», men ikke en entydig uttrykkelig forklaring på mekanismen."
    else:
        result = search(question, topic)
    hits = result["evidence"]
    result["dialogue"] = {}
    result=_with_contrast(result,contrast)
    comparison_bound=_comparison_context(question,result,topic)
    if comparison_bound:
        result["dialogue"]={"comparison_context":comparison_bound}
    if len(hits) == 1:
        hit = hits[0]
        if len(hit["title"]) <= 160:
            result["dialogue"] = {"title": hit["title"]}
            new_bound=_grounded_context(question,result)
            if new_bound:
                result["dialogue"]["grounded_context"]=new_bound
        if result["status"] == "sources_found":
            if q.startswith(("når ", "hvilket år ", "hvor gammel ")):
                result["message"] = "Jeg fant en beslektet kilde, men kan ikke fastslå tidspunktet."
            elif q in {"hva er "+hit["title"].lower(), "hvor ligger "+hit["title"].lower()}:
                result["message"] = "Dette står i demokilden «" + hit["title"] + "»."
    return result
