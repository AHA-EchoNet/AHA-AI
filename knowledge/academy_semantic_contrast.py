"""Authored semantic contrast exercises and source pointers, never trainer records."""
from collections import Counter
from copy import deepcopy
from pilot_quality_audit import digest
from pilot_rights_registry import fingerprint
from academy_context_language import prepare as context_prepare, summary as context_summary

FORMAT = "aha-semantic-contrast-v1"
# Modern dictionary entries inspected for the authored examples. These are
# references, not archived dictionary contents or verified historical readings.
SOURCES = {
    "kunne": "https://ordbokene.no/bm/kunne",
    "kunde": "https://ordbokene.no/bm/kunde",
    "stand": "https://ordbokene.no/bm/stand",
    "ære": "https://ordbokene.no/bm/%C3%A6re",
    "plikt": "https://ordbokene.no/bm/plikt",
    "dannelse": "https://ordbokene.no/bm/dannelse",
    "rolig": "https://ordbokene.no/bm/rolig",
    "urolig": "https://ordbokene.no/bm/urolig",
}
# id, relation, target, original constructed context, clue, options, answer,
# authored explanation, modern dictionary reference keys.
CASES = (
    ("kunde-verb", "homonymy", "kunde", "Hun kunde løfte kassen alene.", "løfte kassen alene",
     ("Et verb som uttrykker evne", "En person som handler"), 0,
     "Infinitiven løfte følger hjelpeverbet; alene peker mot evne.", ("kunne","kunde")),
    ("kunde-noun", "homonymy", "kunde", "En kunde bestilte to brød.", "bestilte to brød",
     ("Et verb som uttrykker evne", "En person som handler"), 1,
     "Artikkelen en og handlingen bestilte viser en kjøper.", ("kunne","kunde")),
    ("stand-condition", "polysemy", "stand", "Sykkelen var i god stand etter reparasjonen.", "etter reparasjonen",
     ("Sosial rang", "Gjenstandens tilstand"), 1,
     "Reparasjonen gjelder sykkelens tilstand, ikke en persons rang.", ("stand",)),
    ("stand-rank", "polysemy", "stand", "De mente at hun giftet seg under sin stand.", "giftet seg under",
     ("Sosial rang", "Gjenstandens tilstand"), 0,
     "Ekteskapet vurderes opp mot hennes plass i samfunnet.", ("stand",)),
    ("aere-verb", "homonymy", "ære", "Vi vil ære dem som bygde skolen.", "vil ære",
     ("Anerkjennelse som substantiv", "Å hedre noen"), 1,
     "Etter vil står et verb som beskriver hva vi ønsker å gjøre.", ("ære",)),
    ("aere-noun", "polysemy", "ære", "Hun fikk ære for arbeidet med biblioteket.", "fikk ære for",
     ("Anerkjennelse av en innsats", "Å utføre en handling"), 0,
     "Ære er her noe hun mottar som følge av innsatsen.", ("ære",)),
    ("plikt-law", "polysemy", "plikt", "Kontrakten fastsatte en plikt til å varsle.", "Kontrakten fastsatte",
     ("En avtalt forpliktelse", "En personlig moralsk overbevisning"), 0,
     "Kontrakten er den uttrykkelige kilden til forpliktelsen.", ("plikt",)),
    ("plikt-moral", "polysemy", "plikt", "Ingen lov krevde det, men han følte en plikt til å hjelpe.", "Ingen lov krevde det",
     ("En avtalt forpliktelse", "En personlig moralsk overbevisning"), 1,
     "Setningen skiller en opplevd moralsk forpliktelse fra lovkrav.", ("plikt",)),
    ("dannelse-process", "polysemy", "dannelse", "Kulden førte til dannelse av is på dammen.", "is på dammen",
     ("Kulturell utvikling", "At noe oppstår"), 1,
     "Isen blir til som følge av kulden.", ("dannelse",)),
    ("dannelse-culture", "polysemy", "dannelse", "Lesing og samtaler bidro til hennes dannelse.", "Lesing og samtaler",
     ("Kulturell utvikling", "At is oppstår"), 0,
     "Aktivitetene knyttes til hennes kunnskap og utvikling.", ("dannelse",)),
    ("rolig-synonym", "context_synonym", "rolig", "Etter at motoren stoppet, lå sjøen rolig.", "lå sjøen",
     ("Stille", "Hektisk"), 0,
     "Stille bevarer betydningen av lite bevegelse i denne sammenhengen.", ("rolig",)),
    ("rolig-antonym", "context_antonym", "rolig", "Hun var rolig før møtet, uten bekymringer.", "uten bekymringer",
     ("Avslappet", "Urolig"), 1,
     "Urolig gir en motsetning på følelsesdimensjonen i setningen.", ("rolig","urolig")),
    ("kunne-ability", "polysemy", "kunne", "Etter kurset sa hun at hun skulle kunne svømme.", "Etter kurset",
     ("Mulighet eller antakelse om en hendelse", "En ferdighet"), 1,
     "Kurset gjør ferdighetslesningen naturlig i denne konstruerte setningen.", ("kunne",)),
    ("kunne-possibility", "polysemy", "kunne", "Det skulle kunne komme snø, ifølge prognosen.", "ifølge prognosen",
     ("Mulighet eller antakelse om en hendelse", "En ferdighet"), 0,
     "Prognosen gjelder en mulig værhendelse, ikke evnen til en person.", ("kunne",)),
    ("stand-uncertain", "insufficient_context", "stand", "Han nevnte stand i brevet.", "nevnte stand",
     ("Sosial rang er sikkert", "Tilstand er sikkert", "Konteksten er utilstrekkelig"), 2,
     "Setningen mangler informasjon som skiller de mulige betydningene.", ("stand",)),
    ("aere-uncertain", "insufficient_context", "ære", "Hun skrev om ære.", "skrev om",
     ("Egen verdighet er sikkert", "Offentlig anseelse er sikkert", "Konteksten er utilstrekkelig"), 2,
     "Verken hvem som vurderer henne eller typen anerkjennelse er oppgitt.", ("ære",)),
)

def span(text, phrase):
    if text.count(phrase) != 1:
        raise ValueError("Evidence must identify one exact occurrence")
    i = text.index(phrase)
    return [i, i+len(phrase)]

def build():
    prompts, answers = [], {}
    for key, relation, target, text, clue, options, answer, explanation, sources in CASES:
        if key in answers or len(set(options)) != len(options) or not 0 <= answer < len(options):
            raise ValueError("Invalid exercise")
        prompts.append(dict(id=key, relation=relation, target=target,
                            text=text, text_sha256=digest(text),
                            target_span=span(text,target), options=list(options),
                            origin="authored_fixture", training_approved=False))
        answers[key] = dict(correct_index=answer, evidence_span=span(text,clue),
                            explanation=explanation, modern_dictionary_urls=[SOURCES[s] for s in sources],
                            historical_claim_verified=False)
    return dict(format=FORMAT, prompts=prompts, answer_key=answers,
                training_started=False, training_approved=0)

def grade(responses):
    bank = build()
    answers = bank["answer_key"]
    if not isinstance(responses,dict) or not set(responses) <= set(answers):
        raise ValueError("Unknown exercise")
    by_id = {p["id"]:p for p in bank["prompts"]}
    result = []
    for key, index in responses.items():
        if type(index) is not int or not 0 <= index < len(by_id[key]["options"]):
            raise ValueError("Invalid option")
        answer = answers[key]
        result.append(dict(id=key, correct=index==answer["correct_index"],
                           feedback=deepcopy(answer)))
    return dict(answered=len(result), correct=sum(r["correct"] for r in result),
                total=len(answers), items=result, model_evaluation=False)

def review_routes(sheet):
    """Retain private authentic passages; add modern dictionary lookup pointers."""
    contextual = context_prepare(sheet)
    context_summary(contextual)
    aliases = {"kunde":("kunde","kunne"),"stand":("stand",),"ære":("ære",),
               "pligt":("plikt",),"plikt":("plikt",),"dannelse":("dannelse",)}
    rows = []
    for row in contextual["rows"]:
        matches = []
        for annotation in row["annotations"]:
            keys = aliases.get(annotation["original"].casefold(),())
            if keys:
                matches.append(dict(start=annotation["start"],end=annotation["end"],
                    original=annotation["original"], modern_dictionary_urls=[SOURCES[k] for k in keys],
                    contextual_meaning="", historical_evidence=[], decision="pending",
                    historical_claim_verified=False, rights_checked=False))
        if matches:
            rows.append(dict(source=deepcopy(row["source"]),original_text=row["original_text"],
                             annotations=matches,training_approved=False))
    return dict(format="aha-semantic-review-routes-v1",source_worksheet_sha256=fingerprint(sheet),
                rows=rows,training_approved=0,training_started=False)

def summary(routes):
    bank = build()
    return dict(authored_exercises=len(bank["prompts"]),
                exercise_categories=dict(sorted(Counter(p["relation"] for p in bank["prompts"]).items())),
                modern_dictionary_entries=len(SOURCES),
                authentic_passages_with_lookup_routes=len(routes["rows"]),
                authentic_lookup_routes=sum(len(r["annotations"]) for r in routes["rows"]),
                historical_glosses_verified=0,training_approved=0,training_started=False)
