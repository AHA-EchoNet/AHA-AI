"""AHA Knowledge Engine: explicit, reviewed import of structured learning data."""
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path, PurePosixPath
from collections import Counter
from urllib.parse import urlparse, quote

KINDS = {'language', 'writing', 'subject', 'place', 'quiz'}
LANG = re.compile(r'^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$')

def clean(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Expected nonempty text')
    return ' '.join(unicodedata.normalize('NFC', value).split())

def fingerprint(value):
    return hashlib.sha256(clean(value).casefold().encode()).hexdigest()

def quiz_prompt(question):
    return f'Spørsmål: {question}\nSvar:'

def quiz_parts(qa):
    return (quiz_prompt(qa['question']),
            f" {qa['answer']}\nForklaring: {qa['explanation']}")

def locator_id(value):
    value = clean(value)
    if len(value) > 512 or any(c.isspace() for c in value):
        raise ValueError('Invalid origin identifier')
    return value

def reviewed_origin(kind, raw):
    if not isinstance(raw, dict):
        raise ValueError('Origin must be an object')
    origin = {}
    keys = {'writing': ('passage_id',), 'language': ('entry_id',),
            'subject': ('record_key',), 'place': ('record_key',),
            'quiz': ('question_key', 'knowledge_unit', 'source_question_id')}
    for key in keys[kind]:
        if raw.get(key) is not None:
            value = raw[key]
            if key == 'source_question_id' and type(value) is int and value >= 0:
                origin[key] = value
            else:
                origin[key] = locator_id(value)
    if kind == 'writing' and {'start_line', 'end_line'} & raw.keys():
        start, end = raw.get('start_line'), raw.get('end_line')
        if type(start) is not int or type(end) is not int or not 1 <= start <= end:
            raise ValueError('Invalid reviewed origin lines')
        origin.update(start_line=start, end_line=end)
    if kind == 'writing' and 'passage_sha256' in raw:
        sha = raw['passage_sha256']
        if not isinstance(sha, str) or not re.fullmatch(r'[0-9a-f]{64}', sha):
            raise ValueError('Invalid reviewed origin digest')
        origin['passage_sha256'] = sha
    if kind in ('subject', 'place') and 'claim_ids' in raw:
        if not isinstance(raw['claim_ids'], list):
            raise ValueError('Origin claim IDs must be a list')
        origin['claim_ids'] = sorted({locator_id(value) for value in raw['claim_ids']})
    if kind == 'subject' and 'trace_type' in raw:
        trace = raw['trace_type']
        key = origin.get('record_key', '')
        claims = origin.get('claim_ids', [])
        if trace == 'concept_definition':
            if not key.startswith('concept:') or not key[len('concept:'):] or claims:
                raise ValueError('Concept definition requires its exact concept record')
        elif trace in ('claim_supported', 'legacy_claim_reference'):
            if key.startswith('concept:') or not key or not claims:
                raise ValueError('Paragraph trace needs its record and claim references')
        else:
            raise ValueError('Unknown subject origin trace')
        origin['trace_type'] = trace
    if kind == 'language' and 'verified_source_urls' in raw:
        if not isinstance(raw['verified_source_urls'], list):
            raise ValueError('Origin source URLs must be a list')
        urls = set()
        for value in raw['verified_source_urls']:
            url = clean(value)
            parsed = urlparse(url)
            if parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None or parsed.password is not None:
                raise ValueError('Origin evidence must use HTTPS URLs without credentials')
            urls.add(url)
        origin['verified_source_urls'] = sorted(urls)
    return origin

def registered_claim_origin(origin, raw, provenance):
    """Validate provenance metadata without treating a registry as fact proof."""
    if not ({"claim_registry","registered_claim_sources"} & raw.keys()):
        return
    if (origin.get("trace_type") not in ("claim_supported","legacy_claim_reference")
            or not origin.get("claim_ids")):
        raise ValueError("Only explicit paragraph claims have registered citations")
    registry=raw.get("claim_registry")
    links=raw.get("registered_claim_sources")
    if (not isinstance(registry,dict) or set(registry)!={"path","revision","sha256","chapter_id"}
            or not isinstance(links,list) or not links):
        raise ValueError("Incomplete claim registry origin")
    revision=registry["revision"]
    path=registry["path"]
    parts=PurePosixPath(path).parts
    if (len(parts)!=5 or parts[:2]!=("data","fagverk") or parts[-1]!="claims.json"
            or parts[-2]!=registry["chapter_id"] or any(x in (".","..") for x in path.split("/"))
            or not re.fullmatch(r"[0-9a-f]{40}",revision)
            or not re.fullmatch(r"[0-9a-f]{64}",registry["sha256"])
            or provenance["revision"]!=revision):
        raise ValueError("Invalid pinned claim registry descriptor")
    prefix="https://github.com/Paradispartiet/History-Go/blob/"+revision+"/"+quote(str(PurePosixPath(path).parent),safe="/")+"/"
    source=provenance["url"]
    if (not source.startswith(prefix) or "/" in source[len(prefix):]
            or not source.endswith(".json") or source==prefix+"claims.json"):
        raise ValueError("Registry does not belong to the reviewed module")
    claims={}
    sources={}
    for link in links:
        if not isinstance(link,dict) or set(link)!={"claim_id","sources"}:
            raise ValueError("Invalid registered claim citation")
        cid=locator_id(link["claim_id"])
        refs=link["sources"]
        if cid in claims or not isinstance(refs,list) or not refs:
            raise ValueError("Duplicate claim or missing citation")
        items={}
        for ref in refs:
            fields={"source_id","url","label","publisher","type","source_location"}
            if not isinstance(ref,dict) or set(ref)!=fields:
                raise ValueError("Invalid registered source fields")
            r={field:clean(ref[field]) for field in fields}
            sid=locator_id(r["source_id"])
            u=urlparse(r["url"])
            if (u.scheme!="https" or not u.hostname or u.username is not None
                    or u.password is not None or any(c.isspace() for c in r["url"])
                    or sid in items or (sid in sources and sources[sid]!=r)):
                raise ValueError("Invalid or conflicting registered source")
            items[sid]=sources[sid]=r
        claims[cid]={"claim_id":cid,"sources":[items[s] for s in sorted(items)]}
    if set(claims)!=set(origin["claim_ids"]):
        raise ValueError("Registered sources do not cover exact paragraph claim IDs")
    origin.update(claim_registry=dict(registry),
                  registered_claim_sources=[claims[s] for s in sorted(claims)])


def local_legacy_origin(origin, raw, provenance):
    """A locally reviewed legacy citation is not a verified chapter registry."""
    bundle=raw["local_reviewed_legacy_claims"]
    if (not isinstance(bundle,dict) or set(bundle)!={"registry","claims","status"}
            or bundle["status"]!="local_editor_review_not_verified_registry"
            or origin.get("trace_type") not in ("claim_supported","legacy_claim_reference")
            or not origin.get("claim_ids")):
        raise ValueError("Invalid local legacy review")
    reg=bundle["registry"]; links=bundle["claims"]
    common={"path","revision","sha256","subject_id","chapter_id","scope"}
    if (not isinstance(reg,dict) or not isinstance(links,list) or not links
            or reg.get("scope")!="pending_only"):
        raise ValueError("Invalid local legacy registry")
    sub,chapter,rev=reg.get("subject_id"),reg.get("chapter_id"),reg.get("revision")
    if (sub not in ("historie","psykologi") or not isinstance(chapter,str)
            or not re.fullmatch(r"[a-z0-9_-]+",chapter) or not isinstance(rev,str)
            or not re.fullmatch(r"[0-9a-f]{40}",rev) or rev!=provenance["revision"]
            or not re.fullmatch(r"[0-9a-f]{64}",reg.get("sha256",""))):
        raise ValueError("Invalid local legacy identity")
    prefix="https://github.com/Paradispartiet/History-Go/blob/"+rev+"/data/fagverk/"+sub+"/"+chapter+"/"
    if (not provenance["url"].startswith(prefix) or "/" in provenance["url"][len(prefix):]
            or not provenance["url"].endswith(".json") or provenance["url"]==prefix+"claims.json"):
        raise ValueError("Local legacy registry is unrelated to reviewed module")
    if sub=="historie":
        src=reg.get("source_registry")
        if (set(reg)!=common|{"source_registry"} or reg["path"]!="data/fag/historie/claims_historie_canonical_v1.json"
                or not isinstance(src,dict) or set(src)!={"path","sha256"}
                or src["path"]!="data/fag/historie/sources_historie_canonical_v1.json"
                or not re.fullmatch(r"[0-9a-f]{64}",src["sha256"])):
            raise ValueError("Invalid subject-wide History registry")
    elif set(reg)!=common or reg["path"]!="data/fagverk/psykologi/"+chapter+"/claims.json":
        raise ValueError("Invalid Psychology chapter registry")
    claims={}; sources={}
    required={"source_id","url","label","publisher","type"}
    for item in links:
        if not isinstance(item,dict) or set(item)!={"claim_id","sources"}:
            raise ValueError("Invalid local legacy claim review")
        cid=locator_id(item["claim_id"])
        if cid in claims or not isinstance(item["sources"],list) or not item["sources"]:
            raise ValueError("Duplicate or incomplete local legacy claim")
        refs={}
        for raw_ref in item["sources"]:
            fields=required|({"source_location"} if sub=="psykologi" else set())
            if not isinstance(raw_ref,dict) or set(raw_ref)!=fields:
                raise ValueError("Invalid local legacy citation fields")
            ref={k:clean(raw_ref[k]) for k in fields}
            sid=locator_id(ref["source_id"]);u=urlparse(ref["url"])
            if (u.scheme!="https" or not u.hostname or u.username is not None or u.password is not None
                    or any(c.isspace() for c in ref["url"]) or sid in refs or (sid in sources and sources[sid]!=ref)):
                raise ValueError("Invalid or conflicting local legacy citations")
            refs[sid]=sources[sid]=ref
        claims[cid]={"claim_id":cid,"sources":[refs[k] for k in sorted(refs)]}
    if set(claims)!=set(origin["claim_ids"]):
        raise ValueError("Local legacy citation coverage mismatch")
    origin["local_reviewed_legacy_claims"]={"registry":reg,"claims":[claims[k] for k in sorted(claims)],
                                           "status":"local_editor_review_not_verified_registry"}


def citations(row):
    return row.get('evidence', [{'source': row['source']}])

def merge_duplicate_evidence(kept, duplicate):
    by_key = {json.dumps(item, ensure_ascii=False, sort_keys=True): item
              for row in (kept, duplicate) for item in citations(row)}
    if len(by_key) > 1 or any('origin' in item for item in by_key.values()):
        kept['evidence'] = [by_key[key] for key in sorted(by_key)]
    facts = set(kept.get('canonical_fact_ids', [])) | set(duplicate.get('canonical_fact_ids', []))
    if facts:
        kept['canonical_fact_ids'] = sorted(facts)

LOCAL_RETRIEVAL_SCOPE = 'local_retrieval_only'
LOCAL_RETRIEVAL_AUTH = {'local_retrieval_approved':True,'factual_reviewed':True,
                        'training_approved':False,'redistribution_approved':False}

def reviewed_paragraph_text(text):
    """Plain, compact editor-reviewed paragraph, kept in full for local retrieval."""
    return (isinstance(text,str) and 30<=len(text)<=1200 and
            re.fullmatch(r"[^.!?;<>\n]+(?:\. [^.!?;<>\n]+){1,3}\.",text) is not None and
            all(len(part.strip())>=8 for part in text[:-1].split(". ")))

def reviewed_limit_text(body, limit):
    """Only a complete, exact suffix of the reviewed paragraph; never synthesize.
    
    Limit may contain one or two complete final sentences. It cannot remove
    qualifiers inside a sentence or stand for a whole generic paragraph.
    """
    if not reviewed_paragraph_text(body) or not isinstance(limit,str):
        return False
    sentences=[part+"." for part in body[:-1].split(". ")]
    return any(limit==" ".join(sentences[-n:]) for n in (1,2) if n<len(sentences))


def reviewed_direct_prefix(body,limit,questions,aliases):
    """Validate an editor-licensed answer prefix without dropping any
    substantive sentence, qualifier, or condition inside it.

    Only the exact, separately reviewed limitation suffix is split off.
    The full paragraph remains the replayable evidence and the client
    displays the limitation beside the direct answer.
    """
    if (not reviewed_limit_text(body,limit) or not isinstance(questions,list)
            or not isinstance(aliases,list) or not 1<=len(questions)<=12
            or any(not isinstance(q,str) or q not in aliases for q in questions)
            or len(set(q.casefold() for q in questions))!=len(questions)):
        raise ValueError("Direct answer requires explicit reviewed questions and complete limitation")
    prefix=body[:-len(limit)].removesuffix(" ")
    if not prefix or prefix+" "+limit!=body:
        raise ValueError("Direct answer does not preserve exact source context")
    return prefix




CALENDAR_REPORT_KINDS = frozenset({"calendar_year","calendar_decade","calendar_century","calendar_interval"})


def reviewed_calendar_bounds(report):
    """Derive inclusive year bounds from an explicit editorial report.
    No natural-language inference, approximation, or invented endpoints.
    A decade means its ten calendar years; an explicit Norwegian 1700-tallet
    means 1700 through 1799 inclusive, not a specific year or duration.
    Ordinal centuries and vague expressions are not interpreted.
    """
    kind=report.get("kind")
    text=report.get("value_text")
    if not isinstance(kind,str) or kind not in CALENDAR_REPORT_KINDS or report.get("unit")!="årstall" or not isinstance(text,str):
        raise ValueError("Invalid reviewed calendar report")
    if kind=="calendar_year" and re.fullmatch(r"[1-9][0-9]{3}",text):
        return int(text),int(text)
    if kind=="calendar_decade" and re.fullmatch(r"[1-9][0-9]{2}0[-–]årene",text):
        start=int(text[:4])
        return start,start+9
    if kind=="calendar_century" and re.fullmatch(r"[1-9][0-9]00[-–]tallet",text):
        start=int(text[:4])
        return start,start+99
    if kind=="calendar_interval" and re.fullmatch(r"[1-9][0-9]{3}[-–][1-9][0-9]{3}",text):
        start,end=int(text[:4]),int(text[5:])
        if start<end and end-start<=100:
            return start,end
    raise ValueError("Invalid reviewed calendar interval")


def reviewed_source_report(body, note):
    """Explicit bounded integer, calendar year, or named attribution report.

    This is metadata about a source's reported value for an existing fact
    target, not an approval of the target or a finding of independent truth.
    Only exact reviewed answer-prefix spans are allowed; attribution is not a count.
    """
    report=note.get("reviewed_source_report")
    if (not isinstance(report,dict) or set(report) not in ({"scope","unit","value_text"},{"scope","unit","value_text","kind"})
            or note.get("reviewed_paragraph") is not True
            or not isinstance(report["scope"],str) or not 12<=len(report["scope"])<=160
            or clean(report["scope"])!=report["scope"] or any(c in report["scope"] for c in "<>\r\n")
            or not isinstance(report["unit"],str)
            or not re.fullmatch(r"[^\W\d_]+(?: [^\W\d_]+){0,2}",report["unit"])
            or not isinstance(report["value_text"],str)
            or not 1<=len(report["value_text"])<=120):
        raise ValueError("Invalid reviewed source report")
    prefix=reviewed_direct_prefix(body,note.get("reviewed_limit"),
                                  note.get("reviewed_direct_questions"),note.get("reviewed_questions"))
    if report.get("kind")=="named_attribution":
        # Only explicitly reviewed names in the exact answer prefix, never
        # infer actors, roles or exclusivity from arbitrary text. A list
        # is limited to four independently named people in the same scope.
        names=report["value_text"].split(" og ")
        name=r"[A-ZÆØÅÉ][^\W\d_]*(?:[-’'][A-ZÆØÅÉ][^\W\d_]*)?(?: [A-ZÆØÅÉ][^\W\d_]*(?:[-’'][A-ZÆØÅÉ][^\W\d_]*)?){0,3}"
        if (report["unit"]!="oppgitt utfører" or not 1<=len(names)<=4
                or any(not re.fullmatch(name,n) for n in names)
                or len({n.casefold() for n in names})!=len(names)
                or len(re.findall(r"(?<!\w)(?:oppgir|navngir) "+re.escape(report["value_text"])+r" som utfører(?!\w)",prefix))!=1):
            raise ValueError("Invalid reviewed named attribution")
        return dict(report)
    if isinstance(report.get("kind"),str) and report["kind"] in CALENDAR_REPORT_KINDS:
        reviewed_calendar_bounds(report)
        # Keep the complete, precisely reviewed literal. Exclude larger
        # ranges, words, signed/decimal values and repeated occurrences.
        pattern=r"(?<![\w+−–-])(?<![0-9][.,])"+re.escape(report["value_text"])+r"(?![\w−–-]|[.,][0-9])"
        if len(re.findall(pattern,prefix))!=1:
            raise ValueError("Invalid reviewed calendar report span")
        return dict(report)
    if not re.fullmatch(r"(?:0|[1-9]\d{0,8}|[1-9]\d{0,2}(?: \d{3}){1,2})",report["value_text"]):
        raise ValueError("Invalid reviewed numeric report")
    if "kind" in report:
        raise ValueError("Invalid reviewed source report kind")
    if report["unit"]=="årstall":
        raise ValueError("Calendar year reports require explicit kind")
    phrase=report["value_text"]+" "+report["unit"]
    if len(re.findall(r"(?<![-−+0-9])(?<![0-9][ \u00a0\u202f.,])"+re.escape(phrase)+r"(?!\w)",prefix))!=1:
        raise ValueError("Reported count must occur exactly in the reviewed answer prefix")
    return dict(report)


REVIEWED_POLARITY_LABELS = {"Ja.", "Nei.", "Uavklart."}
# Intentionally narrow editor-authored question contract. Never infer an
# annotation from a question that merely shares words with this list.
REVIEWED_POLARITY_STARTS = set("betyr deler er fant forteller garanterer gir gjelder gjorde innebærer kan mener omfatter skyldes var vil vurderer viser har hadde undersøker beviser".split())

def reviewed_polarity_entries(body, entries, aliases):
    """Validate whole-sentence evidence and explicitly registered labels.

    The label is a reviewed local interpretation, not inferred factual truth.
    The corpus has no training or redistribution approval.
    """
    if (not reviewed_paragraph_text(body) or not isinstance(entries,list)
            or not 1<=len(entries)<=8 or not isinstance(aliases,list)
            or not all(isinstance(q,str) for q in aliases)):
        raise ValueError("Reviewed polarity requires a complete local paragraph")
    sentences=[part+"." for part in body[:-1].split(". ")]
    spans={" ".join(sentences[i:j]) for i in range(len(sentences))
           for j in range(i+1,min(i+3,len(sentences))+1)}
    seen={clean(q).casefold().removesuffix("?") for q in aliases}
    result=[]
    for item in entries:
        if (not isinstance(item,dict) or set(item)!={"question","answer","span"}):
            raise ValueError("Invalid reviewed polarity annotation")
        q,label,span=item["question"],item["answer"],item["span"]
        if (not isinstance(q,str) or not 12<=len(q)<=200 or clean(q)!=q
                or not q.endswith("?") or "?" in q[:-1] or any(c in q for c in "<>\r\n")
                or q.split()[0].casefold() not in REVIEWED_POLARITY_STARTS
                or not isinstance(label,str) or label not in REVIEWED_POLARITY_LABELS
                or not isinstance(span,str) or span not in spans
                or q.casefold().removesuffix("?") in seen):
            raise ValueError("Invalid or overlapping reviewed polarity question or evidence")
        seen.add(q.casefold().removesuffix("?"))
        result.append(dict(question=q,answer=label,span=span))
    return result


def normalize(row, *, local_retrieval=False):
    if local_retrieval:
        if (row.get('use_scope') != LOCAL_RETRIEVAL_SCOPE or
                not isinstance(row.get('authorization'),dict) or set(row['authorization'])!=set(LOCAL_RETRIEVAL_AUTH) or
                any(row['authorization'].get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items()) or
                row.get('kind') not in {'subject','place'}):
            raise ValueError('Explicit factual and local-only retrieval authorization required')
    elif 'use_scope' in row or 'authorization' in row:
        raise ValueError('Scoped retrieval records cannot enter training')
    if row.get('approved') is not True or row.get('public_content') is not True:
        raise ValueError('Content needs explicit rights and privacy review')
    source = row['source']
    url = clean(source['url'])
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not parsed.hostname or (local_retrieval and (parsed.username is not None or parsed.password is not None or any(c.isspace() for c in url))):
        raise ValueError('Source must have an HTTPS URL')
    provenance = {k: clean(source[k]) for k in ('url', 'revision', 'rights', 'reviewer')}
    kind = row['kind']; language = row['language']
    if kind not in KINDS or not isinstance(language, str) or not LANG.fullmatch(language):
        raise ValueError('Unsupported kind or language')
    raw_origin=row.get('origin', {})
    origin = reviewed_origin(kind, raw_origin)
    if {"claim_registry","registered_claim_sources"} & raw_origin.keys():
        if kind!="subject":
            raise ValueError("Claim registry provenance requires a subject record")
        registered_claim_origin(origin,raw_origin,provenance)
    if "local_reviewed_legacy_claims" in raw_origin:
        if not local_retrieval or kind!="subject" or "claim_registry" in origin:
            raise ValueError("Legacy source review is only available to local retrieval")
        local_legacy_origin(origin,raw_origin,provenance)
    if "local_editorial_summary" in raw_origin:
        note=raw_origin["local_editorial_summary"]
        if (not local_retrieval or kind!="subject" or "local_reviewed_legacy_claims" in origin or "claim_registry" in origin
                or not isinstance(note,dict) or not {"note_type","source_locator","source_claim_reference"} <= set(note)
                or set(note)-{"note_type","source_locator","source_claim_reference","reviewed_questions","reviewed_paragraph","reviewed_limit","reviewed_polarities","reviewed_followups","reviewed_direct_questions","reviewed_source_report"}
                or note["note_type"]!="original_editorial_summary"
                or note["source_claim_reference"] not in row.get("canonical_fact_ids",[])):
            raise ValueError("Original editorial summary requires scoped source claim reference")
        origin["local_editorial_summary"]={"note_type":"original_editorial_summary",
            "source_locator":clean(note["source_locator"]),"source_claim_reference":clean(note["source_claim_reference"])}
        if "reviewed_questions" in note:
            aliases = note["reviewed_questions"]
            if (not isinstance(aliases,list) or not 1<=len(aliases)<=12
                    or any(not isinstance(q,str) or not 12<=len(q)<=200 or not q.endswith("?")
                           or "?" in q[:-1] or any(c in q for c in "<>\r\n") or clean(q)!=q
                           for q in aliases)
                    or len(set(q.casefold() for q in aliases))!=len(aliases)):
                raise ValueError("Invalid individual source-reviewed questions")
            origin["local_editorial_summary"]["reviewed_questions"]=list(aliases)
        if "reviewed_paragraph" in note:
            if note["reviewed_paragraph"] is not True or "reviewed_questions" not in note:
                raise ValueError("A complete locally reviewed paragraph requires reviewed questions")
            origin["local_editorial_summary"]["reviewed_paragraph"]=True
        if "reviewed_limit" in note:
            if note.get("reviewed_paragraph") is not True or not isinstance(note["reviewed_limit"],str):
                raise ValueError("A reviewed limit requires complete reviewed source context")
            origin["local_editorial_summary"]["reviewed_limit"]=note["reviewed_limit"]
        if "reviewed_direct_questions" in note:
            if note.get("reviewed_paragraph") is not True or "reviewed_limit" not in note:
                raise ValueError("Direct answer requires a reviewed paragraph and limitation")
            origin["local_editorial_summary"]["reviewed_direct_questions"]=note["reviewed_direct_questions"]
        if "reviewed_source_report" in note:
            if "reviewed_direct_questions" not in note or "reviewed_polarities" in note:
                raise ValueError("Reviewed source report requires a direct reviewed question without polarity annotation")
            origin["local_editorial_summary"]["reviewed_source_report"]=note["reviewed_source_report"]
        if "reviewed_followups" in note:
            # Explicit, locally reviewed source-to-source question bindings.
            # An elliptical question never becomes a global retrieval alias.
            # The target must also resolve to an independently reviewed exact
            # explicit question and the declared canonical claim at replay.
            links = note["reviewed_followups"]
            def valid_question(q):
                return (isinstance(q,str) and 12<=len(q)<=200 and q.endswith("?")
                        and "?" not in q[:-1] and not any(c in q for c in "<>\r\n")
                        and clean(q)==q)
            if (note.get("reviewed_paragraph") is not True or not isinstance(links,list)
                    or not 1<=len(links)<=12 or any(not isinstance(x,dict)
                    or set(x)!={"question","expanded_question","target_fact_id"}
                    or not valid_question(x["question"]) or not valid_question(x["expanded_question"])
                    or x["question"].casefold()==x["expanded_question"].casefold()
                    or not isinstance(x["target_fact_id"],str)
                    or not re.fullmatch(r"[a-zA-Z0-9_:.\-]{1,200}",x["target_fact_id"])
                    or x["target_fact_id"]==note["source_claim_reference"] for x in links)
                    or len({x["question"].casefold() for x in links})!=len(links)
                    or any(x["question"].casefold() in {q.casefold() for q in note.get("reviewed_questions",[])} for x in links)):
                raise ValueError("Invalid locally reviewed cross-fact follow-up")
            origin["local_editorial_summary"]["reviewed_followups"]=[dict(x) for x in links]
        if "reviewed_polarities" in note:
            if note.get("reviewed_paragraph") is not True:
                raise ValueError("Reviewed polarity requires complete reviewed source context")
            origin["local_editorial_summary"]["reviewed_polarities"]=note["reviewed_polarities"]
    title = clean(row['title']); content = row['content']
    qa = None
    if kind == 'language' and content.get('format') == 'definition':
        if 'translation' in content or 'target_language' in content:
            raise ValueError('Definition must not be mixed with translation')
        term, definition = clean(content['term']), clean(content['definition'])
        body = f'{term} ({language}): {definition}'
    elif kind == 'language':
        target_language = content['target_language']
        if not LANG.fullmatch(target_language): raise ValueError('Invalid target language')
        term, translation = clean(content['term']), clean(content['translation'])
        body = f'{term} ({language}) = {translation} ({target_language}).'
        if content.get('example'): body += ' ' + clean(content['example'])
    elif kind == 'quiz':
        question, answer = clean(content['question']), clean(content['answer'])
        explanation = clean(content['explanation'])
        qa = {'question': question, 'answer': answer, 'explanation': explanation}
        body = ''.join(quiz_parts(qa))
    else:
        body = clean(content['text'])
    if origin.get("local_editorial_summary",{}).get("reviewed_paragraph") is True and not reviewed_paragraph_text(body):
        raise ValueError("Reviewed local paragraph must be 2..4 complete plain sentences")
    local_note=origin.get("local_editorial_summary",{})
    if "reviewed_limit" in local_note and not reviewed_limit_text(body,local_note["reviewed_limit"]):
        raise ValueError("Reviewed limit must preserve one or two exact final sentences")
    if "reviewed_direct_questions" in local_note:
        reviewed_direct_prefix(body,local_note.get("reviewed_limit"),
                               local_note["reviewed_direct_questions"],local_note.get("reviewed_questions"))
        local_note["reviewed_direct_questions"]=list(local_note["reviewed_direct_questions"])
    if "reviewed_source_report" in local_note:
        local_note["reviewed_source_report"]=reviewed_source_report(body,local_note)
    if "reviewed_polarities" in local_note:
        local_note["reviewed_polarities"]=reviewed_polarity_entries(body,local_note["reviewed_polarities"],local_note["reviewed_questions"])
    group = clean(row['group_id']).casefold()
    fact_ids = row.get('canonical_fact_ids', [])
    if not isinstance(fact_ids, list):
        raise ValueError('canonical_fact_ids must be a list of reviewed IDs')
    fact_ids = sorted({clean(fact_id) for fact_id in fact_ids})
    # A chapter's bare claim ID is a source locator, not a global fact ID.
    # Keep the existing origin metadata (registry path, revision, claim IDs)
    # and require an independently reviewed fact identity instead of silently
    # merging different chapters' claim_001. Cover legacy rows even when no
    # registry descriptor was supplied; the exact pinned source URL identifies
    # their chapter module. An explicit existing KU reference is not rewritten.
    if (kind == 'subject' and parsed.hostname == 'github.com'
            and re.fullmatch(r'/Paradispartiet/History-Go/blob/[0-9a-f]{40}/data/fagverk/[^/]+/[^/]+/[^/]+\.json',
                             parsed.path)):
        local_ids = set(origin.get('claim_ids', []))
        invalid_facts = {fact_id for fact_id in fact_ids
                         if re.fullmatch(r'claim_[0-9]+', fact_id, re.IGNORECASE)
                         or (fact_id in local_ids and not fact_id.startswith('ku_')
                             and ('local_editorial_summary' not in origin
                                  or ':' not in fact_id))}
        if invalid_facts:
            raise ValueError('Chapter-local source claim IDs are not canonical fact IDs: '
                             + ', '.join(sorted(invalid_facts)))
    if local_retrieval and not fact_ids: raise ValueError('Local retrieval requires reviewed canonical fact IDs')
    if len(body) > 100000: raise ValueError('Split overly large documents before import')
    return {'id': clean(row['id']), 'kind': kind, 'language': language, 'title': title,
            'group_id': group, 'text': body, 'qa': qa, 'source': provenance,
            **({'evidence': [{'source': provenance, 'origin': origin}]} if origin else {}),
            **({'canonical_fact_ids': fact_ids} if fact_ids else {}),
            **({'use_scope':LOCAL_RETRIEVAL_SCOPE,'authorization':dict(LOCAL_RETRIEVAL_AUTH)} if local_retrieval else {}),
            'fingerprint': fingerprint(body)}

def split_for(group):
    bucket = int(hashlib.sha256(('aha-v1:' + group).encode()).hexdigest()[:8], 16) % 100
    return 'test' if bucket < 10 else 'validation' if bucket < 20 else 'train'

def read_jsonl(path, *, local_retrieval=False):
    with Path(path).open(encoding='utf-8') as handle:
        for lineno, line in enumerate(handle, 1):
            if line.strip():
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict): raise ValueError('Expected object')
                    yield normalize(row,local_retrieval=local_retrieval)
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    raise ValueError(f'{path}:{lineno}: {e}') from e

def collect_records(paths, *, local_retrieval=False):
    # Fail closed before creating output files. Duplicate text across source groups
    # must be resolved manually so related facts cannot cross the evaluation boundary.
    records, ids, seen, fact_groups = [], set(), {}, {}
    for path in paths:
        for row in read_jsonl(path,local_retrieval=local_retrieval):
            if row['id'] in ids: raise ValueError(f"Duplicate ID: {row['id']}")
            ids.add(row['id'])
            # Check before exact-text deduplication: a second source may add a
            # verified fact ID even if the wording has already appeared.
            for fact_id in row.get('canonical_fact_ids', []):
                if fact_groups.setdefault(fact_id, row['group_id']) != row['group_id']:
                    raise ValueError(f'Canonical fact in different groups: {fact_id}')
            key = row['fingerprint']
            if key in seen:
                kept = seen[key]
                if kept['group_id'] != row['group_id']: raise ValueError('Duplicate text in different groups')
                merge_duplicate_evidence(kept, row)
                continue
            seen[key] = row; row['split'] = LOCAL_RETRIEVAL_SCOPE if local_retrieval else split_for(row['group_id']); records.append(row)
    if not records: raise ValueError('No reviewed records')
    records.sort(key=lambda r:r['id'])
    return records,ids,fact_groups

def build(paths, out):
    records,ids,fact_groups=collect_records(paths)
    out = Path(out)
    if out.exists(): raise ValueError('Output directory already exists; use a new directory')
    out.mkdir(parents=True)
    def write(name, rows):
        (out / name).write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True)+'\n' for r in rows),encoding='utf-8')
    for split in ('train','validation','test'):
        write(split+'.jsonl', [r for r in records if r['split']==split])
    write('search.jsonl', [r for r in records if r['split']=='train' and r['kind']!='quiz'])
    write('exam.jsonl', [r for r in records if r['split']=='test' and r['qa']])
    counts = dict(Counter(r['split'] for r in records))
    report = {'records':len(records),'groups':len({r['group_id'] for r in records}),
              'canonical_facts_checked':len(fact_groups),
              'by_kind':dict(Counter(r['kind'] for r in records)), 'by_split':counts,
              'duplicates_removed':len(ids)-len(records),
              'search_records':sum(r['split']=='train' and r['kind']!='quiz' for r in records),
              'exam_questions':sum(r['split']=='test' and r['qa'] is not None for r in records),
              'warnings':[f'No records in {s}' for s in ('train','validation','test') if not counts.get(s)]}
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return report

def tokens(text):
    return set(re.findall(r'\w+', unicodedata.normalize('NFC',text).casefold()))

def search(path, query, limit=5):
    terms=tokens(query)
    if not terms: return []
    matches=[]
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        r=json.loads(line)
        score=2*len(terms & tokens(r['title']))+len(terms & tokens(r['text']))
        if score: matches.append((score,r))
    return [{'score':score,'title':r['title'],'text':r['text'],'source':r['source'],
             'evidence':citations(r)}
            for score,r in sorted(matches,key=lambda p:(-p[0],p[1]['id']))[:limit]]

if __name__=='__main__':
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build'); b.add_argument('inputs',nargs='+'); b.add_argument('--out',required=True)
    s=sub.add_parser('search'); s.add_argument('index'); s.add_argument('query')
    a=p.parse_args(); result=build(a.inputs,a.out) if a.cmd=='build' else search(a.index,a.query)
    print(json.dumps(result,ensure_ascii=False,indent=2))
