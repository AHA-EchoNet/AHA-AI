"""Original synthetic sentence transformations; separate from frozen grammar v1."""
from norwegian_grammar import VERBS, group_for

def records():
    for split, verbs in VERBS.items():
        for infinitive, present, past in verbs:
            key="verb-"+infinitive
            exercises=(
                ("negation",f"Gjør setningen nektende: Ada {present}.",f"Ada {present} ikke.","I hovedsetningen står ikke etter det finitte verbet."),
                ("question",f"Gjør setningen til et ja/nei-spørsmål: Ada {present}.",f"{present.capitalize()} Ada?","I ja/nei-spørsmål står det finitte verbet først."),
                ("subordinate",f"Fullfør med Ada, {past} og ikke: Jeg vet at ___.",f"Ada ikke {past}","I leddsetningen står ikke foran det finitte verbet."),
                ("inversion",f"Begynn med Nå: Ada {present}.",f"Nå {present} Ada.","Et innledende tidsledd etterfølges av det finitte verbet."),
            )
            for skill, question, answer, explanation in exercises:
                yield dict(id=f"grammar-v2:{key}:{skill}",kind="quiz",language="nb",
                    title="Norsk setningsbygning: "+skill,group_id=group_for(key,split),
                    canonical_fact_ids=["synthetic-grammar:"+key],approved=True,public_content=True,
                    source=dict(url="https://example.invalid/aha-grammar-v2/"+key,
                        revision="grammar-v2",rights="Original synthetic fixture",reviewer="synthetic-generator"),
                    content=dict(question=question,answer=answer,explanation=explanation))
