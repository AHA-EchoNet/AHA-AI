"""Synthetic Bokmål curriculum. Validation and test lexemes never enter training."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"knowledge"))
from knowledge import quiz_prompt, split_for
from norwegian_grammar import records, NAMES
from aha_tokenizer import learn, BOS, EOS, PAD

COMMON = "benk butikk ball by dag dal del fisk fuglehund gang gutt hatt hest kveld kniv lampeskjerm lyd matrett måned ost park penn person planteplass pris sal skog skål stein telefon tur vei venn vegg vind".split()
NEUTER = "bein fjell gulv hav hjul lys navn ord skip språk spill spor svar tog verk".split()
WEAK = "bade banke danse dusje fiske hente hoppe kaste koste lage lande lytte pakke passe plukke regne rense rydde samle savne snakke starte stoppe takke vente virke".split()
EXPLICIT = """bake bakte|hilse hilste|koke kokte|leke lekte|male malte|trene trente|tenke tenkte|kjøre kjørte|høre hørte|lære lærte|møte møtte|ringe ringte|prøve prøvde|trenge trengte|leve levde|smile smilte|vise viste|seile seilte|lyse lyste|tåle tålte|føle følte|kjenne kjente|lure lurte|svare svarte|rope ropte|drømme drømte|sitte satt|holde holdt|hjelpe hjalp|vinne vant|ligge lå|komme kom""".split("|")
EXTRA_VERBS = [(v,v+"r",v+"t") for v in WEAK] + [
    (v,v+"r",past) for v,past in (s.split() for s in EXPLICIT)]
EXTRA_NOUNS = [(n,n+"en",n+"er",n+"ene") for n in COMMON] + [
    (n,n+"et",n,n+"ene") for n in NEUTER]
PEOPLE = ("Ada","Emil","Nora","Ivar","Ida","Jon","Eva","Liv")
ITEMS = ("penn","ball","katt","bok","bil","hatt","stol","sykkel")
COLORS = ("rød","gul","blå","grønn")


def grammar(split):
    if split not in ("train","validation"):
        raise ValueError("Only practice and validation")
    for record in records():
        if split_for(record["group_id"]) == split:
            item = record["content"]
            yield record["title"].split(": ")[1], quiz_prompt(item["question"]), item["answer"]


def extra():
    for n, definite, plural, many in EXTRA_NOUNS:
        for base, form, answer in ((n,"bestemt form entall",definite),
                                   (n,"ubestemt form flertall",plural),
                                   (plural,"bestemt form flertall",many)):
            yield "substantiv", quiz_prompt(f"Skriv «{base}» i {form}. Svar med ett ord."), answer
    for v, now, past in EXTRA_VERBS:
        for tense, answer in (("presens",now),("preteritum",past)):
            yield "verbbøying",quiz_prompt(f"Skriv «{v}» i {tense}."),answer
        for name in NAMES:
            yield "ordstilling",quiz_prompt(f"Begynn med «I går» og skriv om: «{name} {past} i stuen.»"),f"I går {past} {name} i stuen."
            yield "ordstilling",quiz_prompt(f"Fullfør leddsetningen med ordene «{name}», «{now}» og «ikke»: Jeg vet at ___."),f"{name} ikke {now}"


def dialogue(split):
    if split not in ("train","validation"):
        raise ValueError("Invalid split")
    for i, name in enumerate(PEOPLE):
        for j, item in enumerate(ITEMS):
            if (i==j) != (split=="validation"):
                continue
            for color in COLORS:
                q = f"Kilde:\n{name} har en {color} {item}.\nSpørsmål: Hvilken farge har gjenstanden?\nSvar:"
                yield "kildesvar", q, color
                q = f"Bruker: {name} har en {color} {item}.\nAHA: Jeg forstår.\nBruker: Hvem har den?\nSvar:"
                yield "oppfølging", q, name


def curriculum(extended):
    rows = list(grammar("train"))
    if extended:
        rows.extend(extra())
        rows.extend(dialogue("train"))
    return rows


def tokenizer():
    # Compress only fixed prompt scaffolding. Keep unseen Norwegian stems spellable.
    return learn(["Spørsmål: ","\nSvar:", " i bestemt form entall. Svar med ett ord.",
                  " i ubestemt form flertall. Svar med ett ord.", " i bestemt form flertall.",
                  "Begynn med «I går» og skriv om: «"," i stuen.»",
                  "Fullfør leddsetningen med ordene «", "» og «ikke»: Jeg vet at ___.",
                  "Sett adjektivet «", "» i riktig form: ", "» i flertall: flere ",
                  "Kilde:\n", "Hvilken farge har gjenstanden?", "Bruker: ", "AHA: Jeg forstår.",
                  "Hvem har den?", "Skriv «","» i presens.", "» i preteritum."]*2, 440)


def encode(tok, row, block=128):
    _, prompt, answer = row
    context = [BOS] + tok.encode(prompt)
    target = tok.encode(" "+answer) + [EOS]
    ids = context + target
    if len(ids)-1 > block:
        raise ValueError("Exercise too long")
    return ids[:-1], [PAD]*(len(context)-1) + target

# Same premise, three independently scored questions. The fourth phrasing
# and the diagonal name/object pairs occur only in validation.
FORMS = (
    ("Hvem har den?", "Hvilken farge har gjenstanden?", "Hva har personen?"),
    ("Hva heter personen?", "Hva er fargen?", "Hvilken gjenstand er det?"),
    ("Hvem eier den?", "Hvilken farge har den?", "Hva eier personen?"),
    ("Hvem har gjenstanden?", "Hvilken farge er det på den?", "Hva har personen her?"),
)


def contrast(split):
    if split not in ("train", "validation"):
        raise ValueError("Invalid split")
    for i, name in enumerate(PEOPLE):
        for j, item in enumerate(ITEMS):
            if (i == j) != (split == "validation"):
                continue
            for color in COLORS:
                for k in (range(3) if split == "train" else (0,3)):
                    for index, (question, answer) in enumerate(zip(FORMS[k],(name,color,item))):
                        prefix = f"Kilde:\n{name} har en {color} {item}.\n"
                        prompt = prefix + quiz_prompt(question)
                        skill = ("person","farge","ting")[index]
                        if split == "validation":
                            skill = ("ny_" if k == 3 else "kjent_") + skill
                        yield skill, prompt, answer


def conflicts(split):
    if split not in ("train", "validation"):
        raise ValueError("Invalid split")
    subjects = ("koppen","veggen","genseren","sokken","boken","bilen","hatten","pennen")
    for i, noun in enumerate(subjects):
        for j, color in enumerate(COLORS):
            if (i % 4 == j) != (split == "validation"):
                continue
            for left in ("", "ikke "):
                for right in ("", "ikke "):
                    prompt = (f"A: {noun} er {left}{color}. B: {noun} er {right}{color}.\n"
                              + quiz_prompt("Er kildene enige?"))
                    yield "enighet", prompt, "Ja" if left == right else "Nei"


def varied_training():
    # The color prompt in FORMS[0] is already present in the expanded curriculum.
    seen = set()
    for row in curriculum(True) + list(contrast("train")) + list(conflicts("train")):
        if row[1] not in seen:
            yield row
            seen.add(row[1])

# Additional training variants. Preserve both earlier validation forms.
PRACTICE_FORMS = (
    ("Hvem holder den?", "Hva er fargen på den?", "Hva slags ting eier personen?"),
    ("Hvem har denne tingen?", "Hvilken farge beskrives?", "Hva heter tingen?"),
    ("Hvem er eieren?", "Oppgi gjenstandens farge.", "Oppgi navnet på gjenstanden."),
    ("Hva heter eieren?", "Si hvilken farge den har.", "Hvilken ting har personen?"),
    ("Hvem er nevnt her?", "Hva er fargen på tingen?", "Hva har eieren?"),
    ("Oppgi navnet på personen.", "Hvilken farge ser vi?", "Hva slags gjenstand er det?"),
    ("Hvem tilhører tingen?", "Hva er gjenstandens farge?", "Hva er det som tilhører eieren?"),
    ("Hvem har den her?", "Hvilken farge har denne tingen?", "Hva er det personen eier?"),
)
FRESH_FORM = ("Hvem har tingen?", "Hvilken farge har tingen?", "Hva er det personen har?")


def paraphrases(split):
    if split not in ("train", "validation"):
        raise ValueError("Invalid split")
    forms = PRACTICE_FORMS if split=="train" else (FRESH_FORM,)
    for i,name in enumerate(PEOPLE):
        for j,item in enumerate(ITEMS):
            if (i==j) != (split=="validation"):
                continue
            for color in COLORS:
                prefix = f"Kilde:\n{name} har en {color} {item}.\n"
                for questions in forms:
                    for skill,q,answer in zip(("person","farge","ting"),questions,(name,color,item)):
                        yield ("fersk_" if split=="validation" else "")+skill, prefix+quiz_prompt(q), answer


def sentences(split, explicit=False):
    """Matched evidence cases. Hold back diagonal pairs and one question."""
    if split not in ("train", "validation"):
        raise ValueError("Invalid split")
    questions = ("Hva vet vi om fargen?", "Hva sier kilden om fargen?",
                 "Hvilken farge kan vi fastslå?")
    for i, name in enumerate(PEOPLE):
        for j, item in enumerate(ITEMS):
            if (i == j) != (split == "validation"):
                continue
            subject = item.capitalize() + "en"
            if item == "sykkel":
                subject = "Sykkelen"
            for k, color in enumerate(COLORS):
                other = COLORS[(k+1) % len(COLORS)]
                fact = f"{name} har en {color} {item}."
                cases = [
                    ("observasjon", fact, f"Ifølge kilden er {subject.lower()} {color}."),
                    ("hypotese", f"Kanskje har {name} en {color} {item}.",
                     f"{subject} kan være {color}, men det er usikkert."),
                    ("motstrid", fact + f" {subject} er {other}.",
                     "Kilden oppgir to ulike farger."),
                ]
                if k == 0:
                    cases.append(("mangler", f"{name} har en {item}.",
                                  "Kilden oppgir ingen farge."))
                for skill, source, answer in cases:
                    for q in (questions[:2] if split == "train" else questions[2:]):
                        yield "setning_"+skill, "Kilde:\n"+source+"\n"+quiz_prompt(q + " Svar med en hel setning." if explicit else q), answer


def word_tokenizer():
    """Learn only within words, with capped counts to limit template dominance."""
    from collections import Counter
    from itertools import chain
    import re
    counts = Counter()
    for _, question, answer in chain(varied_training(), paraphrases("train"),
                                     sentences("train", True)):
        counts.update(re.findall(r"\w+", question))
        counts.update(re.findall(r"\w+", answer))
    return learn([word for word,n in sorted(counts.items())
                  for _ in range(min(n, 32))], tokenizer().vocab_size)


def course(split):
    """Hold out every diagonal name/item combination across all lessons."""
    if split not in ("train", "validation"):
        raise ValueError("Invalid split")
    for i, name in enumerate(PEOPLE):
        for j, item in enumerate(ITEMS):
            if (i == j) != (split == "validation"):
                continue
            for verb, present, past in (("hente","henter","hentet"),
                                       ("finne","finner","fant"),
                                       ("kjøpe","kjøper","kjøpte"),
                                       ("velge","velger","valgte")):
                for tense, form in (("nå",present),("i går",past)):
                    prompt = f"{name} / {verb} / en {item} / {tense}"
                    yield "setning_svo", quiz_prompt(prompt), f"{name} {form} en {item}."
            for color in COLORS:
                for reason in ("liker","foretrekker"):
                    source = f"{name} velger en {item}. Grunn: {name} {reason} {color} farge."
                    yield ("setning_fordi", quiz_prompt(source+" Bruk fordi."),
                           f"{name} velger en {item} fordi {name} {reason} {color} farge.")


def lesson_order(seed, mixed):
    import random
    # Batch IDs determine the examples independently of presentation order.
    order = list(range(3000))
    if mixed:
        early = order[:1000]
        random.Random(seed+9000).shuffle(early)
        order[:1000] = early
    return order


def conversation(split):
    """Synthetic speakers explicitly supply pronouns. Hold out name/item pairs."""
    if split not in ("train", "validation"):
        raise ValueError("Invalid split")
    for i, name in enumerate(PEOPLE):
        for j, item in enumerate(ITEMS):
            if (i == j) != (split == "validation"):
                continue
            for pronoun in ("han", "hun"):
                prefix = f"Bruker: {name} ({pronoun})"
                for verb, now, past in (("hente","henter","hentet"),("kjøpe","kjøper","kjøpte")):
                    for tag, time, form in (("fortid","i går",past),("nåtid","nå",now),
                                            ("fremtid","i morgen","skal "+verb)):
                        q = f"{prefix} – {verb} en {item}.\nAHA: Når?\nBruker: {time}.\nSvar:"
                        yield "setning_"+tag, q, f"{pronoun.capitalize()} {form} en {item} {time}."
                for link, condition, action in (
                    ("fordi","er fin","velger"),
                    ("derfor","er fin","velger"),
                    ("men","er dyr","velger"),
                    ("selv om","er dyr","velger")):
                    subject = "Sykkelen" if item=="sykkel" else item.capitalize()+"en"
                    a = f"{subject} {condition}"
                    b = f"{name} {action} den"
                    q = f"{prefix}. {a}. {b}.\nAHA: Bindeord?\nBruker: {link}.\nSvar:"
                    if link == "derfor":
                        answer = f"{a}. Derfor {action} {pronoun} den."
                    elif link == "men":
                        answer = f"{a}, men {pronoun} {action} den."
                    else:
                        answer = f"{pronoun.capitalize()} {action} den {link} {a.lower()}."
                    yield "setning_dialog_"+link.replace(" ","_"), q, answer


def contrast_dialogue(split):
    """Withhold one tense per verb and one connector per item, for both pronouns."""
    for index,(skill,q,v) in enumerate(conversation(split)):
        item = next(i for i,n in enumerate(ITEMS) if n in q.lower())
        slot = index % 10
        novel = slot in (item % 3, 3+(item+1)%3, 6+item%4)
        if novel and split == "train":
            continue
        yield (skill.replace("setning_", "setning_ny_") if novel else skill),q,v


def review_batch(previous, dialogue_rows, policy):
    """Input order: six general, two sentence, eight evidence exercises."""
    if len(previous) != 16 or len(dialogue_rows) != 8:
        raise ValueError("Unexpected batch size")
    if policy == "standard":
        return previous[3:11] + dialogue_rows
    if policy == "evidence":
        return previous[5:13] + dialogue_rows
    raise ValueError("Unknown review policy")


def retention(before, after):
    """Compare per-question outcomes in the same fixed validation order."""
    if len(before) != len(after):
        raise ValueError("Mismatched validation sets")
    kept = sum(a and b for a,b in zip(before,after))
    return dict(kept=kept, lost=sum(before)-kept, gained=sum(after)-kept,
                before=sum(before), after=sum(after), regression=sum(after)<sum(before))


def review_queue(mastered, correct, seed):
    """Refresh a finite queue, without repeating an item within a window."""
    import random
    pending = sorted(mastered - correct)
    random.Random(seed).shuffle(pending)
    return mastered | correct, pending


def prioritize(rows, pool, pending):
    """Replace at most two of the five evidence slots in a review batch."""
    if len(rows) != 16:
        raise ValueError("Expected 16 rows")
    result = list(rows)
    used = 0
    while pending and used < 2:
        candidate = pool[pending.pop()]
        if candidate not in result:
            result[6+used] = candidate
            used += 1
    return result, used


def balance_review(rows, pools, queues, step):
    """Protect evidence and dialogue. Keep at least half of general draws."""
    if len(rows) != 16:
        raise ValueError("Expected 16 rows")
    batch = list(rows)
    used = []
    if step % 2 == 0:
        # Rotate first choice so a long grammar queue cannot starve agreement.
        choices = ["grammar", "agreement"]
        if step % 4 == 0:
            choices.reverse()
        slot = 0
    else:
        choices = ["syntax"]
        slot = 1
    for key in choices:
        while queues[key]:
            item = pools[key][queues[key].pop()]
            if item not in batch:
                batch[slot] = item
                used.append(key)
                return batch, used
    return batch, used


def context_pairs(split):
    """Adjacent examples ask contrasting questions about the same turns."""
    if split not in ("train", "validation"):
        raise ValueError("Invalid split")
    for i, first in enumerate(PEOPLE):
        for j, second in enumerate(PEOPLE):
            if i == j or (i//2 == j//2) != (split == "validation"):
                continue
            for k,common in enumerate(ITEMS):
                neuter = ("kart","hus","brev","lys","tog","glass","bord","spill")[(k+i+j)%8]
                for swap in (False,True):
                    one,two = (("et "+neuter,"en "+common) if swap else
                               ("en "+common,"et "+neuter))
                    scene = f"Bruker: {first} har {one}. {second} har {two}.\nAHA: Ok.\nBruker: "
                    for word,owner in zip(("den","det"),(second,first) if swap else (first,second)):
                        yield "ctx_object",scene+f"Hvem har {word}?\nSvar:",owner
                    for p1,p2 in (("han","hun"),("hun","han")):
                        prompt = f"Bruker: {first} ({p1}) har {one}. {second} ({p2}) har {two}.\nAHA: Ok.\nBruker: "
                        for pronoun in ("han","hun"):
                            yield "ctx_person",prompt+f"Hva har {pronoun}?\nSvar:",(one if pronoun==p1 else two)[3:]
                    for subject in (first,second):
                        replacement = ITEMS[(k+1+(i*3+j)%7)%len(ITEMS)]
                        prompt = scene+f"Rettelse: {subject} har en {replacement} i stedet. "
                        for name,obj in ((first,one),(second,two)):
                            tag = "ctx_changed" if name==subject else "ctx_unchanged"
                            yield tag,prompt+f"Hva har {name}?\nSvar:",replacement if name==subject else obj[3:]
