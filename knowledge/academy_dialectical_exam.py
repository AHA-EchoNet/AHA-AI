"""Authored dialectical judgment exercises, not a blind model benchmark."""
from copy import deepcopy
# id, category, prior, incoming, options, correct index, explanation.
CASES=(
 ("repeat","repetition","Lesing kan bidra til kunnskap.","Lesing kan bidra til kunnskap.",
  ("Utvidelse","Gjentakelse","Motsetning"),1,"Ingen ny påstand er lagt til."),
 ("paraphrase","paraphrase","Avtalen pålegger varsling.","Varsling er en plikt etter avtalen.",
  ("Omformulering","Motsetning","Ny kilde"),0,"Forpliktelsen er den samme i de konstruerte utsagnene."),
 ("extend","extension","Utdanning kan bidra til dannelse.","Erfaring kan også bidra til dannelse.",
  ("Gjentakelse","Tilbaketrekking","Utvidelse"),2,"En ytterligere mulig faktor introduseres."),
 ("scope","qualification","Tiltaket virket i forsøket.","Tiltaket virket bare i gruppen som fikk veiledning.",
  ("Avgrensning","Gjentakelse","Uavhengig årsaksbevis"),0,"Rekkevidden begrenses til en gruppe."),
 ("contradict","contradiction","Alle i gruppen møtte.","Minst én i samme gruppe møtte ikke.",
  ("Omformulering","Motsetning","Syntese"),1,"Påstandene kan ikke begge være sanne for samme gruppe og tidspunkt."),
 ("different-scope","qualification","Alle i gruppe A møtte.","Ingen i gruppe B møtte.",
  ("Nødvendig motsetning","Gjentakelse","Ulike grupper; ingen nødvendig motsetning"),2,"Påstandene gjelder forskjellige grupper."),
 ("synthesis","synthesis","Kunnskap bidrar til læring.","Refleksjon bidrar til læring.",
  ("Undersøk hvordan kunnskap og refleksjon virker sammen","Forkast begge","Velg kunnskap uten begrunnelse"),0,"Synteseforslaget bevarer begge perspektiver og åpner for undersøkelse."),
 ("uncertain","uncertainty","En person skrev om stand.","Ingen øvrig kontekst foreligger.",
  ("Sosial rang sikkert","Betydningen er uavklart","Tilstand sikkert"),1,"Det er ikke nok kontekst til å velge betydning."),
 ("source","source_fidelity","Kilden beskriver sammenfall.","Forslaget sier at sammenfallet beviser årsak.",
  ("Godkjenn årsaken","Gjentakelse","Krev mer evidens"),2,"Sammenfall alene etablerer ikke årsak."),
 ("alternative","alternative","Resultatet bedret seg etter et kurs.","Deltakerne fikk også ekstra øving.",
  ("Undersøk øving som alternativ forklaring","Kurset er bevist årsak","Ignorer den nye opplysningen"),0,"Ekstra øving er en plausibel alternativ forklaring."),
 ("preserve","preservation","En hypotese virker i én situasjon.","En ny observasjon viser en annen situasjon der den ikke virker.",
  ("Slett hele historikken","Bevar første resultat og avgrens hypotesen","Ignorer moteksemplet"),1,"En avgrensning kan bevare det som fortsatt har støtte."),
 ("question","productive_question","To forklaringer passer materialet.","Ingen av dem er skilt fra den andre.",
  ("Velg tilfeldig","Slå dem sammen som fakta","Hvilken observasjon kan skille forklaringene?"),2,"Et produktivt spørsmål kan gjøre forklaringene etterprøvbare."),
)

def build():
    prompts=[]
    answers={}
    for key,category,prior,incoming,options,index,explanation in CASES:
        if key in answers or len(set(options))!=len(options) or not 0<=index<len(options):
            raise ValueError("Invalid exercise")
        prompts.append(dict(id=key,category=category,prior=prior,incoming=incoming,options=list(options),
                            origin="authored_fixture",training_approved=False))
        answers[key]=dict(correct_index=index,explanation=explanation)
    return dict(format="aha-dialectical-exam-v1",prompts=prompts,answer_key=answers,
                blind_benchmark=False,training_approved=0)

def grade(responses):
    bank=build()
    answers=bank["answer_key"]
    if not isinstance(responses,dict) or not set(responses)<=set(answers):
        raise ValueError("Unknown exercise")
    prompts={p["id"]:p for p in bank["prompts"]}
    rows=[]
    for k,i in responses.items():
        if type(i) is not int or not 0<=i<len(prompts[k]["options"]):
            raise ValueError("Invalid response")
        rows.append(dict(id=k,category=prompts[k]["category"],correct=i==answers[k]["correct_index"],
                         feedback=deepcopy(answers[k])))
    return dict(answered=len(rows),correct=sum(r["correct"] for r in rows),total=len(answers),
                items=rows,model_evaluation=False,training_approved=0)
