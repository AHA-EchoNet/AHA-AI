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

def normalize(row):
    if row.get('approved') is not True or row.get('public_content') is not True:
        raise ValueError('Content needs explicit rights and privacy review')
    source = row['source']
    url = clean(source['url'])
    parsed = urlparse(url)
    if parsed.scheme != 'https' or not parsed.hostname:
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
    group = clean(row['group_id']).casefold()
    fact_ids = row.get('canonical_fact_ids', [])
    if not isinstance(fact_ids, list):
        raise ValueError('canonical_fact_ids must be a list of reviewed IDs')
    fact_ids = sorted({clean(fact_id) for fact_id in fact_ids})
    if len(body) > 100000: raise ValueError('Split overly large documents before import')
    return {'id': clean(row['id']), 'kind': kind, 'language': language, 'title': title,
            'group_id': group, 'text': body, 'qa': qa, 'source': provenance,
            **({'evidence': [{'source': provenance, 'origin': origin}]} if origin else {}),
            **({'canonical_fact_ids': fact_ids} if fact_ids else {}),
            'fingerprint': fingerprint(body)}

def split_for(group):
    bucket = int(hashlib.sha256(('aha-v1:' + group).encode()).hexdigest()[:8], 16) % 100
    return 'test' if bucket < 10 else 'validation' if bucket < 20 else 'train'

def read_jsonl(path):
    with Path(path).open(encoding='utf-8') as handle:
        for lineno, line in enumerate(handle, 1):
            if line.strip():
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict): raise ValueError('Expected object')
                    yield normalize(row)
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    raise ValueError(f'{path}:{lineno}: {e}') from e

def build(paths, out):
    # Fail closed before creating output files. Duplicate text across source groups
    # must be resolved manually so related facts cannot cross the evaluation boundary.
    records, ids, seen, fact_groups = [], set(), {}, {}
    for path in paths:
        for row in read_jsonl(path):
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
            seen[key] = row; row['split'] = split_for(row['group_id']); records.append(row)
    if not records: raise ValueError('No reviewed records')
    records.sort(key=lambda r:r['id'])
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
