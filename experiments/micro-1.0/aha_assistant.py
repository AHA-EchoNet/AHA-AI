"""Source-first AHA query interface. Unverified model text is never an answer."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"knowledge"))
from knowledge import citations, tokens, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH
from role_find import find_grounded, scope_rows, TOPIC_DESCRIPTION_SELECTOR, LOCATION_SELECTOR, LIMIT_SELECTOR, POLARITY_SELECTOR, REVIEWED_POLARITY_SELECTOR, REVIEWED_REPORT_CONFLICT_SELECTOR, REVIEWED_YEAR_SCOPE_SELECTOR, compare_topics, comparison_query, reviewed_local_paragraph, calendar_relation_message
from answer_audit import audit

INDEX = "retrieval/search.jsonl"
STOP = set("hva hvem hvor hvordan hvorfor hvilken hvilket hvilke når er var har hadde kan skal vil og eller i på av til fra for om en ei et den det de som med jeg du meg deg seg sin sitt dette denne fortell forklar betyr ligger".split())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verified_bytes(root, corpus_id, allow_demo=False, *, local_retrieval=False):
    root=Path(root)
    raw=(root/"manifest.json").read_bytes()
    if sha(raw)!=corpus_id or (root/"manifest.sha256").read_text().strip()!=corpus_id:
        raise ValueError("Retrieval corpus checksum mismatch")
    m=json.loads(raw)
    if local_retrieval:
        auth=m.get("authorization")
        if (allow_demo or m.get("format")!="aha-local-retrieval-v1" or m.get("mode")!=LOCAL_RETRIEVAL_SCOPE
                or not isinstance(auth,dict) or set(auth)!=set(LOCAL_RETRIEVAL_AUTH)
                or any(auth.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items())
                or set(m.get("files",{}))!={INDEX}
                or (root/"trainer").exists() or (root/"evaluation").exists()):
            raise ValueError("Explicit stand-alone local retrieval package required")
    elif m["format"]!="aha-corpus-v1" or (m["mode"]!="reviewed" and not (allow_demo and m["mode"]=="demo")):
        raise ValueError("Reviewed corpus required; demo requires explicit opt-in")
    data=(root/INDEX).read_bytes()
    info=m["files"][INDEX]
    if sha(data)!=info["sha256"] or len(data)!=info["bytes"]:
        raise ValueError("Retrieval index checksum mismatch")
    return data,m["mode"],info["sha256"]


def parse_index(data, *, local_retrieval=False):
    rows=[json.loads(line) for line in data.splitlines() if line.strip()]
    seen=set()
    for r in rows:
        if local_retrieval:
            auth=r.get("authorization")
            if (r.get("use_scope")!=LOCAL_RETRIEVAL_SCOPE or r.get("split")!=LOCAL_RETRIEVAL_SCOPE
                    or r["kind"] not in ("subject","place") or not isinstance(auth,dict)
                    or set(auth)!=set(LOCAL_RETRIEVAL_AUTH)
                    or any(auth.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items())
                    or not r.get("canonical_fact_ids") or r.get("qa") is not None or r["id"] in seen):
                raise ValueError("Ineligible local retrieval row")
        elif ("use_scope" in r or "authorization" in r or r["split"]!="train"
                or r["kind"] not in ("language","writing","subject","place") or r["id"] in seen):
            raise ValueError("Ineligible retrieval row")
        seen.add(r["id"])
    return rows


def load_index(root, corpus_id, allow_demo=False, *, local_retrieval=False):
    data,mode,_=verified_bytes(root,corpus_id,allow_demo,local_retrieval=local_retrieval)
    return parse_index(data,local_retrieval=local_retrieval),mode


class VerifiedIndexCache:
    """One corpus per local server; always recheck manifest and index bytes."""
    def __init__(self,root,corpus_id,allow_demo=False,*,local_retrieval=False):
        self.root=Path(root)
        self.corpus_id=corpus_id
        self.allow_demo=allow_demo
        self.local_retrieval=local_retrieval
        self._key=None
        self._rows=None
        self._terms=None

    def read(self,root,corpus_id,allow_demo=False,*,local_retrieval=False):
        if (Path(root)!=self.root or corpus_id!=self.corpus_id or allow_demo!=self.allow_demo or local_retrieval!=self.local_retrieval):
            raise ValueError("Cache corpus binding mismatch")
        data,mode,digest=verified_bytes(root,corpus_id,allow_demo,local_retrieval=local_retrieval)
        key=(mode,digest)
        if self._key!=key:
            rows=parse_index(data,local_retrieval=local_retrieval)
            terms={r["id"]:(frozenset(tokens(r["title"])),frozenset(tokens(r["text"]))) for r in rows}
            self._rows,self._terms,self._key=rows,terms,key
        return self._rows,mode,self._terms


def validate_query(question, limit):
    if not isinstance(question,str) or not question.strip() or len(question)>2000:
        raise ValueError("Question must contain 1..2000 characters")
    if type(limit) is not int or not 1<=limit<=10:
        raise ValueError("Limit must be 1..10")


def retrieve(rows, question, limit=3, *, indexed_terms=None):
    validate_query(question,limit)
    terms=tokens(question)-STOP
    if not terms:
        return []
    ranked=[]
    for r in rows:
        raw_title,raw_body=(indexed_terms[r["id"]] if indexed_terms is not None else
                            (tokens(r["title"]),tokens(r["text"])))
        title=raw_title-STOP
        body=raw_body-STOP
        overlap=terms & (title|body)
        # Conservative lexical baseline: at least half of the content terms.
        if not overlap or 2*len(overlap)<len(terms):
            continue
        score=3*len(terms&title)+len(terms&body)
        ranked.append((score,r,overlap))
    return [{"record_id":r["id"],"title":r["title"],"kind":r["kind"],
             "quote":r["text"],"score":score,"matched_terms":sorted(overlap),
             "citations":[{"url":e["source"]["url"],"revision":e["source"]["revision"],
                           **({"origin":e["origin"]} if "origin" in e else {})}
                          for e in citations(r)]}
            for score,r,overlap in sorted(ranked,key=lambda x:(-x[0],x[1]["id"]))[:limit]]



# Candidate navigation only. These suffixes are intentionally limited to
# common Norwegian noun inflections and genitive; this is not a parser.
_NAV_STOP = STOP | set("også egentlig noen noe samme andre annen annet to tre flere alle alltid aldri ikke bare omhandler handler mener undersøkte undersøker studien studie forskning forfatterne forfattere teori teorien modell modellen fant funnet viser beskriver forklaring forskjell sammenheng mellom sammen hvordan hvilken hvilke hvilken tid lenge bør må gjøre se vis si nytt mer følge henger betyr ønsket undersøke forfatter forfatteren forskjeller mulig mulige tilbake".split())
_NAV_SUFFIX = ("itet","hetene","ernes","enes","heten","ende","ers","ens","ets","ene","ane","er","en","et","s")

def navigation_terms(text):
    words={word for word in tokens(text) if word.isalpha() and len(word)>=4 and word not in _NAV_STOP}
    normalized=set()
    for word in words:
        for suffix in _NAV_SUFFIX:
            if word.endswith(suffix) and len(word)-len(suffix)>=(6 if suffix=="itet" else 4):
                word=word[:-len(suffix)]
                break
        if word not in _NAV_STOP:
            normalized.add(word)
    return normalized

def local_reviewed_candidates(rows, question, limit=3):
    """Suggest reviewed topics for an unanswered question; never extract an answer.

    Match only source-scoped original paragraphs, using titles, explicit
    reviewed-question text and the source-bound paragraph. A single match
    must be unique in this eligible index and occur in title/reviewed question.
    Without an anchor match, require at least two non-generic body matches,
    including one rare word in the eligible index. Candidate text and citation bytes come from the original verified record.
    """
    q=navigation_terms(question)
    if not q:
        return []
    eligible=[]
    for r in rows:
        if not reviewed_local_paragraph(r):
            continue
        anchors=navigation_terms(r["title"])
        for c in citations(r):
            for phrase in c["origin"]["local_editorial_summary"]["reviewed_questions"]:
                anchors |= navigation_terms(phrase)
        body=navigation_terms(r["text"])
        eligible.append((r,anchors,body))
    df=Counter(t for _,anchors,body in eligible for t in anchors|body)
    ranked=[]
    for r,anchors,body in eligible:
        overlap=q&(anchors|body)
        anchor_overlap=q&anchors
        unique=any(df[t]==1 for t in anchor_overlap)
        if not overlap or (len(overlap)<2 and not unique):
            continue
        # A body-only hit may be relevant even without an exact wording
        # match to the reviewed question. Require two distinct terms and
        # one rare body term; never turn this into a grounded answer.
        if not anchor_overlap and (len(overlap)<2 or not any(df[t]<=2 for t in overlap)):
            continue
        score=sum((6 if df[t]==1 and t in anchors else 3 if t in anchors else 2 if df[t]<=2 else 1)/df[t] for t in overlap)
        ranked.append((score,r,overlap))
    # Navigation results intentionally have no answer, no semantic certainty,
    # and no conversation binding. The user can ask the exact reviewed topic.
    return [{"record_id":r["id"],"title":r["title"],"kind":r["kind"],
             "quote":r["text"],"score":round(score,4),"matched_terms":sorted(overlap),
             "citations":[{"url":e["source"]["url"],"revision":e["source"]["revision"],
                           **({"origin":e["origin"]} if "origin" in e else {})}
                          for e in citations(r)]}
            for score,r,overlap in sorted(ranked,key=lambda x:(-x[0],x[1]["id"]))[:limit]]


def ask(root, corpus_id, question, allow_demo=False, limit=3, predict=None, token_budget=None, topic=None, *, index_cache=None,local_retrieval=False):
    validate_query(question,limit)
    if local_retrieval and (predict is not None or token_budget is not None):
        raise ValueError("Local retrieval-only sources cannot be sent to model generation")
    if index_cache is None:
        rows,mode=load_index(root,corpus_id,allow_demo,local_retrieval=local_retrieval)
        indexed_terms=None
    else:
        rows,mode,indexed_terms=index_cache.read(root,corpus_id,allow_demo,local_retrieval=local_retrieval)
    rows=scope_rows(rows,topic,indexed_terms=indexed_terms)
    base={"question":question,"corpus_id":corpus_id,"corpus_mode":mode}
    def checked(result):
        return deepcopy({**result,"answer_audit":audit(result,rows,question,corpus_id,mode)})
    comparison=compare_topics(rows,question,indexed_terms=indexed_terms)
    if comparison is not None:
        status=comparison["status"]
        # A descriptive comparison can refer to one text that discusses
        # both sides, rather than two literal titles. Keep quoted titles and
        # ambiguous comparisons strict. Only suggest a single verified passage
        # that has a distinct lexical match on each side; never infer a relation.
        if local_retrieval and status=="not_in_source" and not any(c in question for c in ('«','»','"')):
            pair=comparison_query(question)
            if pair:
                left,right=map(navigation_terms,pair)
                hits=[h for h in local_reviewed_candidates(rows,question,limit)
                      if set(h["matched_terms"])&(left-right) and set(h["matched_terms"])&(right-left)]
                if len(hits)==1:
                    return checked({**base,"status":"sources_found","answer":None,"evidence":hits,
                                    "message":"Jeg fant en mulig fagtekst som omtaler begge sider av spørsmålet. Den er ikke en verifisert sammenligning."})
        messages={
            "compared":"Slik beskriver fagkildene de to begrepene. Kildene gir ikke i seg selv en bekreftet analyse av forskjellen.",
            "ambiguous":"Flere fagkilder passer til minst ett begrep. Jeg kan ikke velge mellom dem sikkert.",
            "needs_review":"Jeg kan ikke sammenligne disse begrepene sikkert. Bruk gjerne anførselstegn rundt hvert begrep.",
            "not_in_source":"Jeg mangler en entydig fagkilde for minst ett av begrepene.",
        }
        return checked({**base,"status":"grounded_comparison" if status=="compared" else status,
                       "answer":None,"evidence":comparison.get("evidence",[]),"message":messages[status]})
    grounded=find_grounded(rows,question,indexed_terms=indexed_terms)
    def navigation():
        if not local_retrieval:
            return None
        hits=local_reviewed_candidates(rows,question,limit)
        if not hits:
            return None
        return checked({**base,"status":"sources_found","answer":None,"evidence":hits,
                        "message":"Jeg fant mulige gjennomgåtte emner, men kan ikke gi et sikkert svar på akkurat denne formuleringen. Velg et emne for å lese den avgrensede fagteksten."})
    if grounded is not None:
        status=grounded["status"]
        if status=="scoped_reports" and grounded["method"]==REVIEWED_YEAR_SCOPE_SELECTOR:
            reports=grounded["reports"]
            relations=grounded.get("calendar_relations")
            message=("Kildene oppgir tidsangivelser: "+"; ".join(x["scope"]+": "+x["value_text"] for x in reports)
                +". "+calendar_relation_message(relations) if relations is not None else
                "Kildene oppgir årstall med ulik avgrensning: "+"; ".join(x["scope"]+": "+x["value_text"] for x in reports)
                +". Årstallene er ikke uten videre svar på samme historiske spørsmål. Jeg kan ikke slå dem sammen eller konkludere at de er motstridende uten å identifisere hendelsene.")
            return checked({**base,"status":"grounded_scoped_reports","answer":None,
                "evidence":grounded["evidence"],"scoped_source_reports":reports,"grounded":grounded,
                **({"calendar_relations":relations} if relations is not None else {}),"message":message})
        if status=="conflict" and grounded["method"]==REVIEWED_REPORT_CONFLICT_SELECTOR:
            return checked({**base,"status":"grounded_conflict","answer":None,
                "evidence":grounded["evidence"],"source_report_values":grounded["reports"],"grounded":grounded,
                "message":("Kildene navngir ulike utførere for samme uttrykkelig avgrensede spørsmål. Jeg viser kildeutsagnene uten å velge hvem som faktisk utførte arbeidet. Opplysningene er ikke uavhengig bekreftet." if grounded["reports"][0].get("kind")=="named_attribution" else "Kildene oppgir ulike tall for samme avgrensede spørsmål. Jeg viser alle rapporterte verdier; kildene alene avgjør ikke hvilket tall som er riktig eller hvorfor de skiller seg.")})
        if status=="conflict" and grounded["method"]==POLARITY_SELECTOR:
            return checked({**base,"status":"grounded_conflict","answer":None,
                "evidence":grounded["evidence"],"source_polarities":grounded["polarities"],"grounded":grounded,
                "message":"To kildeoppføringer gir motsatte svar på den samme avgrensede formuleringen. Jeg kan ikke avgjøre hvilken som er riktig uten mer kontekst og kildekontroll."})
        if status=="not_in_source" and (candidate:=navigation()) is not None:
            return candidate
        messages={
            "answered":"Svaret står i ett kildeutdrag i dette søket.",
            "ambiguous":"Mer enn ett svar passer. Prøv et emne fra kildetittelen.",
            "needs_review":"Minst én mulig kilde er uklar. Jeg svarer ikke uten tydelig støtte.",
            "not_in_source":"Jeg fant ikke støtte for et svar i dette kildesøket.",
        }
        if status=="answered" and grounded["method"]==TOPIC_DESCRIPTION_SELECTOR:
            messages["answered"]="Dette er fagkildens egen beskrivelse av emnet."
        if local_retrieval and status=="answered" and any(
                c.get("origin",{}).get("local_editorial_summary") for h in grounded.get("evidence",[]) for c in h.get("citations",[])):
            messages["answered"]="Dette er et lokalt redaksjonelt sammendrag av den oppgitte kilden, ikke et ordrett eksternt sitat."
        if status=="answered" and grounded["method"]==LIMIT_SELECTOR:
            messages["answered"]="Dette er en uttrykkelig faglig avgrensning fra det samme redaksjonelle notatet. Hele notatet følger med som belegg."
        if status=="answered" and grounded["method"]==REVIEWED_POLARITY_SELECTOR:
            messages["answered"]=("Det redaksjonelt gjennomgåtte kildegrunnlaget avgjør ikke denne påstanden. Uavklart betyr ikke at den er feil."
                                  if grounded["answer"].startswith("Uavklart. ") else
                                  "Dette er en avgrenset tolkning av det redaksjonelt gjennomgåtte fagnotatet. Hele notatet følger som belegg, ikke en uavhengig sannhetskontroll.")
        if status=="answered" and grounded["method"]==POLARITY_SELECTOR:
            messages["answered"]={"Ja.":"Kilden bekrefter den uttrykkelig oppgitte påstanden.",
                                  "Nei.":"Kilden motsier den uttrykkelig oppgitte påstanden.",
                                  "Uavklart.":"Kilden sier uttrykkelig at dette er uavklart."}[grounded["answer"]]+" Dette gjelder kildens utsagn, ikke en uavhengig sannhetskontroll."
        if status=="answered" and grounded["method"]==LOCATION_SELECTOR:
            messages["answered"]="Dette er den uttrykkelige plasseringen i kildeteksten, ikke en bekreftet nåværende posisjon."
        return checked({**base,"status":"grounded_answer" if status=="answered" else status,
                "answer":grounded.get("answer"),"evidence":grounded.get("evidence",[]),
                "grounded":grounded,"message":messages[status]})
    if (candidate:=navigation()) is not None:
        return candidate
    # A generic prompt must not retrieve arbitrary reviewed paragraphs simply
    # because a common word appears in one of them. Legacy rows keep their
    # original lexical selection path.
    fallback_rows=[r for r in rows if not reviewed_local_paragraph(r)] if local_retrieval else rows
    evidence=retrieve(fallback_rows,question,limit,indexed_terms=indexed_terms)
    result={**base,
            "status":"sources_found" if evidence else "no_relevant_source",
            "answer":None,"evidence":evidence,
            "message":("Her er mulige relevante kildeutdrag. De er ikke et verifisert svar."
                       if evidence else "Jeg fant ingen tilstrekkelig relevant kilde.")}
    if predict is not None and evidence:
        # A draft is a separately labeled experiment, not a sourced assertion.
        prompt=f"Kilde:\n{evidence[0]['quote']}\nSpørsmål: {question}\nSvar:"
        if token_budget is None or not token_budget(prompt):
            result["experimental_generation"]={"status":"context_too_long"}
        else:
            sample=predict(prompt)
            result["experimental_generation"]={"status":"unverified",
                "text":sample["continuation"],"valid_utf8":sample["valid_utf8"],
                "warning":"Modelltekst er ikke faktasjekket og kan være feil."}
    return checked(result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("corpus_id")
    p.add_argument("question")
    p.add_argument("--allow-demo",action="store_true")
    p.add_argument("--local-retrieval",action="store_true",help="Explicit source-only corpus; no model generation")
    p.add_argument("--topic",help="optional exact words from the source title")
    p.add_argument("--checkpoint",type=Path)
    p.add_argument("--tokenizer",type=Path)
    p.add_argument("--experimental-draft",action="store_true")
    a=p.parse_args()
    predict=budget=None
    if a.local_retrieval and (a.allow_demo or a.experimental_draft or a.checkpoint or a.tokenizer):
        p.error("Local retrieval does not permit demo or model generation")
    if a.experimental_draft:
        if not a.checkpoint or not a.tokenizer:
            p.error("Experimental draft requires checkpoint and tokenizer")
        import torch
        from generate import open_model,generate
        torch.set_num_threads(2)
        model,tok,meta=open_model(a.checkpoint,a.tokenizer)
        if meta["corpus_id"]!=a.corpus_id:
            p.error("Model and source corpus do not match")
        if meta["mode"]!="reviewed" and not a.allow_demo:
            p.error("Synthetic model requires --allow-demo")
        budget=lambda prompt:1+len(tok.encode(prompt))+16<=model.config["block"]
        predict=lambda prompt:generate(model,tok,prompt,count=16,temperature=0)
    elif a.checkpoint or a.tokenizer:
        p.error("Model files require --experimental-draft")
    print(json.dumps(ask(a.corpus,a.corpus_id,a.question,a.allow_demo,
                         predict=predict,token_budget=budget,topic=a.topic,local_retrieval=a.local_retrieval),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
