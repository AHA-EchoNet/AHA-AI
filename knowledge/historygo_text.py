"""Read-only, reviewed PlaceCard and Fagverket adapters for History Go."""
import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlparse

from knowledge import clean, normalize, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH


def plain(value):
    value = clean(value)
    if re.search(r"<[^>]+>", value):
        raise ValueError("Markup requires a separate reviewed conversion")
    return value


def candidates(doc, layout):
    result = {}

    def add(key, title, text, hints, trace_type):
        key = clean(key)
        if key in result:
            raise ValueError(f"Duplicate source key: {key}")
        result[key] = {"title": clean(title), "text": text, "source_hints": hints,
                       "trace_type": trace_type}

    if layout == "place":
        place_id = clean(doc["id"])
        for field in ("desc", "popupDesc"):
            if field in doc:
                add(f"{place_id}:{field}", doc["name"], plain(doc[field]), [], "place_description")
    elif layout == "fagverk":
        declared = doc.get("claimIds")
        if declared is not None and (not isinstance(declared, list) or any(not isinstance(v, str) or not v.strip() for v in declared)):
            raise ValueError("Invalid declared claim IDs")
        for section in doc["sections"]:
            sid = clean(section["id"])
            paragraphs, claims = section["paragraphs"], section["paragraphClaimIds"]
            if (not isinstance(paragraphs, list) or not isinstance(claims, list)
                    or len(paragraphs) != len(claims)):
                raise ValueError("Paragraph and claim arrays must align")
            traces = section.get("paragraphTraceTypes")
            if traces is not None and (not isinstance(traces, list) or len(traces) != len(paragraphs)):
                raise ValueError("Paragraph trace array must align")
            for index, (paragraph, ids) in enumerate(zip(paragraphs, claims)):
                trace = traces[index] if traces is not None else "legacy_claim_reference"
                if not isinstance(ids, list):
                    raise ValueError("Invalid paragraph claim list")
                if trace == "analytical":
                    if ids:
                        raise ValueError("Analytical paragraph unexpectedly has claim IDs")
                    # Analytical teaching material needs its own review lane.
                    # Never silently turn it into factual training content.
                    continue
                if trace not in (("claim_supported",) if traces is not None else ("legacy_claim_reference",)) or not ids:
                    raise ValueError("Paragraph must have source claim IDs")
                refs = [clean(v) for v in ids]
                if declared is not None and any(v not in declared for v in refs):
                    raise ValueError("Paragraph references undeclared claim")
                add(f"{sid}:p{index+1}", section["title"], plain(paragraph),
                    refs, trace)
        for concept in doc.get("concepts", []):
            add("concept:" + clean(concept["id"]), concept["term"],
                plain(concept["definition"]), [], "concept_definition")
    else:
        raise ValueError("Unsupported layout")
    if not result:
        raise ValueError("No supported content")
    return result



STRICT_BIOLOGY_SCHEMA="history_go_fagverk_biologi_strict_domain_v1"
STRICT_BIOLOGY_REGISTRY="data/fag/natur/biologi/source_registry_v1.json"

def strict_biology_pending(raw,path,revision,registry_raw):
    """Inventory the existing strict Biology domain layout, for editorial review only.

    Its source registry is subject-wide and the upstream 'verified' result is
    NOT independent support or an approval to answer/train. This lane cannot
    be converted to a local corpus by toggling the older approval fields.
    """
    parts=PurePosixPath(path).parts
    if (len(parts)!=5 or parts[:4]!=("data","fagverk","natur","biologi")
            or not re.fullmatch(r"[0-9a-f]{40}",revision)
            or not parts[-1].endswith(".json") or registry_raw is None):
        raise ValueError("Pinned strict Biology chapter and source registry required")
    doc=json.loads(raw);registry=json.loads(registry_raw)
    if not isinstance(doc,dict) or not isinstance(registry,dict) or not isinstance(doc.get("id"),str):
        raise ValueError("Expected strict Biology chapter and source registry objects")
    if (doc.get("schema")!=STRICT_BIOLOGY_SCHEMA or doc.get("subject_id")!="natur"
            or doc.get("canonical_subcategory_id")!="biologi"
            or doc.get("source_registry")!=STRICT_BIOLOGY_REGISTRY
            or doc.get("id")+".json"!=parts[-1] or doc.get("chapter_id")!=doc.get("id")
            or registry.get("schema")!="history_go_biologi_source_registry_v1"
            or registry.get("owner_subject_id")!="natur" or registry.get("canonical_subcategory_id")!="biologi"):
        raise ValueError("Strict Biology schema, owner, registry or path mismatch")
    def rows(value,what):
        if not isinstance(value,list) or not value or any(not isinstance(x,dict) for x in value):
            raise ValueError("Expected nonempty "+what)
        return value
    def distinct_ids(values,what):
        if (not isinstance(values,list) or not values or any(not isinstance(x,str) or not x.strip() or x!=x.strip() for x in values)
                or len(set(values))!=len(values)):
            raise ValueError("Invalid or duplicate "+what)
        return values
    def index(items,what):
        index={}
        for x in rows(items,what):
            key=x.get("id")
            if not isinstance(key,str) or not key or key!=key.strip() or key in index:
                raise ValueError("Missing or duplicate "+what+" ID")
            index[key]=x
        return index
    src=index(registry["sources"],"source")
    for sid,r in src.items():
        u=r.get("url")
        if not isinstance(u,str):raise ValueError("Source URL missing")
        parsed=urlparse(u)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None or any(c.isspace() for c in u):
            raise ValueError("Unsafe strict Biology source URL")
        for field in ("label","publisher","type","source_location"):
            if not isinstance(r.get(field),str) or not r[field].strip():
                raise ValueError("Missing strict Biology source metadata")
    claims=index(doc["verifiedClaims"],"claim")
    topics=index(doc["source_first"]["topic_briefs"],"topic")
    declared_sources=set(distinct_ids(doc["source_first"]["source_ids"],"chapter source references"))
    if not declared_sources<=set(src):raise ValueError("Unresolved chapter source reference")
    declared=set()
    for tid,v in topics.items():
        ids=set(distinct_ids(v["planned_claim_ids"],"planned claim references"))
        if ids&declared or not ids<=set(claims) or any(claims[c].get("topic_id")!=tid for c in ids):
            raise ValueError("Strict Biology planned claim assignment mismatch")
        declared|=ids
    if declared!=set(claims):raise ValueError("Missing strict Biology planned claims")
    result={};seen_sections=set()
    for module in index(doc["modules"],"module").values():
        for section in rows(module["sections"],"section"):
            sid=section.get("id")
            if sid in seen_sections or sid not in topics:raise ValueError("Unexpected or duplicate Biology section")
            seen_sections.add(sid)
            if clean(section.get("title"))!=clean(topics[sid].get("title")):raise ValueError("Biology topic/section title mismatch")
            for p in rows(section["paragraphs"],"paragraph"):
                cid=p.get("claim_id")
                if not isinstance(cid,str) or cid not in claims or cid in result:raise ValueError("Unresolved or duplicate Biology paragraph claim")
                c=claims[cid]
                source_ids=distinct_ids(c["source_ids"],"claim source references")
                if (c.get("topic_id")!=sid or set(distinct_ids(p["source_ids"],"paragraph source references"))!=set(source_ids)
                       or not set(source_ids)<=declared_sources):raise ValueError("Biology claim/paragraph/source mismatch")
                # Preserve upstream's status as metadata. It does not approve access.
                if c.get("status")!="verified":raise ValueError("Only upstream registered claim status accepted in pinned inventory")
                text=plain(p["text"]);claim_text=plain(c["claim"])
                if not text or not claim_text:raise ValueError("Empty strict Biology content")
                bound_sources=[{"source_id":x,"url":src[x]["url"],
                                **{k:src[x][k] for k in ("label","publisher","type","source_location")}}
                               for x in sorted(source_ids)]
                result[cid]={"title":clean(section["title"]),"candidate_trace":{"type":"strict_biology_paragraph",
                          "source_claim_ids":[cid],"text_sha256":hashlib.sha256(text.encode()).hexdigest(),
                          "claim_sha256":hashlib.sha256(claim_text.encode()).hexdigest()},
                    "source_topic_id":sid,"upstream_claim_status":c["status"],
                    "pending_claim_sources":[{"claim_id":cid,"sources":bound_sources,
                                             "issues":["independent_factual_review_required","canonical_identity_not_approved","rights_not_approved"]}]}
    if set(result)!=set(claims) or seen_sections!=set(topics):raise ValueError("Incomplete strict Biology paragraph inventory")
    questions=index(doc["assessment"]["questions"],"question");cases=index(doc["assessment"]["caseTasks"],"case")
    distribution={}
    for q in questions.values():
        choices=q.get("choices");ix=q.get("correctIndex")
        if (not isinstance(choices,list) or len(choices)!=4 or any(not isinstance(v,str) or not v.strip() for v in choices)
                or type(ix) is not int or not 0<=ix<len(choices) or q.get("topic_id") not in topics):
            raise ValueError("Malformed strict Biology question")
        distribution[str(ix)]=distribution.get(str(ix),0)+1
    for case in cases.values():
        if not set(distinct_ids(case["source_ids"],"case source references"))<=declared_sources:
            raise ValueError("Unresolved strict Biology case source")
    desc={"schema":STRICT_BIOLOGY_SCHEMA,"path":STRICT_BIOLOGY_REGISTRY,"revision":revision,
          "sha256":hashlib.sha256(registry_raw).hexdigest(),"chapter_id":doc["id"],
          "source_registry_size":len(src),"topic_count":len(topics),"claim_count":len(result),
          "questions_held":len(questions),"cases_held":len(cases),"answer_distribution":distribution,
          "review_only":True,"local_retrieval_allowed":False,"training_allowed":False,"canonical_write":False}
    return desc,result

HEALTH_MODULE_SCHEMA = "history_go_fagverk_health_module_v1"
HEALTH_SAFETY_PATH = "data/fag/helse/clinical_safety_contract_helse_v1.json"
HEALTH_CONTROLS = {
    "population_and_scope_boundary", "evidence_strength_and_uncertainty",
    "association_not_individual_prediction", "education_not_personal_medical_advice",
    "urgent_help_signposting_when_relevant",
}
HEALTH_FORBIDDEN = {
    "individuell diagnose eller differensialdiagnose",
    "individuell prognose, triage eller risikoklassifisering",
    "personlig dose-, behandlings- eller seponeringsanbefaling",
    "påstander som erstatter akuttjeneste eller autorisert helsepersonell",
}


def is_health_source_path(path):
    return isinstance(path, str) and path.startswith("data/fagverk/helse/")


def health_module_pending(raw, path, revision, registry_raw, safety_raw, chapter_descriptor_raw):
    """Clinical education intake for review only; do not serve or train.

    The actual existing health modules have chapter-local claim ledgers.
    A section's declared citations can differ from its claim's citations.
    Keep that discrepancy visible, and do not silently merge source scopes.
    """
    parts = PurePosixPath(path).parts
    if (len(parts) != 5 or parts[:3] != ("data", "fagverk", "helse")
            or not re.fullmatch(r"[a-z0-9-]+", parts[3])
            or not re.fullmatch(r"\d{2}-[a-z0-9-]+\.json", parts[4])
            or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or any(x is None for x in (registry_raw, safety_raw, chapter_descriptor_raw))):
        raise ValueError("Pinned health module, claim ledger, safety contract and chapter required")
    module, ledger, safety, chapter = map(json.loads, (raw, registry_raw, safety_raw, chapter_descriptor_raw))
    cid = parts[3]
    ledger_path = str(PurePosixPath(path).parent / "claims.json")
    chapter_path = str(PurePosixPath(path).parent.with_suffix(".json"))
    if (module.get("schema") != HEALTH_MODULE_SCHEMA or module.get("id") != parts[4][:-5]
            or chapter.get("schema") != "history_go_fagverk_chapter_v1"
            or chapter.get("subject_id") != "helse" or chapter.get("id") != cid
            or chapter.get("chapter_id") != cid or chapter.get("claimsFile") != ledger_path
            or chapter.get("sourceFirst") is not True or chapter.get("claimTraceRequired") is not True
            or chapter.get("safetyContractFile") != HEALTH_SAFETY_PATH
            or ledger.get("schema") != "history_go_fagverk_chapter_claims_v1"
            or ledger.get("subject_id") != "helse" or ledger.get("chapter_id") != cid
            or not isinstance(chapter.get("sourceBriefFile"), str)
            or not chapter["sourceBriefFile"].startswith("data/fag/helse/")
            or ledger.get("sourceBriefFile") != chapter["sourceBriefFile"]):
        raise ValueError("Health module/ledger/chapter identity mismatch")
    if (safety.get("schema") != "history_go_health_education_safety_contract_v1"
            or safety.get("subject_id") != "helse" or safety.get("status") != "blocking"
            or not HEALTH_FORBIDDEN <= set(safety.get("forbidden", []))
            or not HEALTH_CONTROLS <= set(safety.get("required_content_controls", []))):
        raise ValueError("Health non-individualizing safety contract missing or weakened")

    def distinct(items, label):
        if (not isinstance(items, list) or not items
                or any(not isinstance(s, str) or not s.strip() or s != s.strip() for s in items)
                or len(set(items)) != len(items)):
            raise ValueError("Invalid health " + label)
        return set(items)

    def indexed(items, label):
        if not isinstance(items, list) or not items or any(not isinstance(x, dict) for x in items):
            raise ValueError("Invalid health " + label)
        distinct([x.get("id") for x in items], label + " IDs")
        return {x["id"]: x for x in items}

    if path not in distinct(chapter.get("moduleFiles"), "chapter module list"):
        raise ValueError("Health module not owned by chapter")
    emne = distinct(chapter.get("emne_ids"), "chapter topics")
    sources = indexed(ledger.get("sources"), "source registry")
    evidence = {}
    for sid, s in sources.items():
        url = s.get("url")
        if not isinstance(url, str):
            raise ValueError("Missing health source URL")
        u = urlparse(url)
        if (u.scheme != "https" or not u.hostname or u.username is not None
                or u.password is not None or any(c.isspace() for c in url)):
            raise ValueError("Unsafe health source URL")
        fields = ("title", "publisher", "type", "source_location", "evidence_role")
        if any(not isinstance(s.get(k), str) or not s[k].strip() for k in fields):
            raise ValueError("Incomplete health source metadata")
        evidence[sid] = {"source_id": sid, "url": url, **{k: s[k] for k in fields}}
    claims = indexed(ledger.get("claims"), "claim ledger")
    records, seen_paragraph_ids = {}, set()
    mismatched = 0
    for section_id, sec in indexed(module.get("sections"), "sections").items():
        if not distinct(sec.get("emne_ids"), "section topics") <= emne:
            raise ValueError("Health section escapes chapter topic scope")
        sec_source = distinct(sec.get("source_ids"), "section sources")
        if not sec_source <= set(sources):
            raise ValueError("Unknown health section sources")
        paragraphs, bindings = sec.get("paragraphs"), sec.get("paragraphClaimIds")
        paragraph_ids = sec.get("paragraphIds")
        if (not isinstance(paragraphs, list) or not paragraphs or not isinstance(bindings, list)
                or len(paragraphs) != len(bindings)):
            raise ValueError("Health paragraph/claim alignment error")
        if paragraph_ids is not None:
            explicit = distinct(paragraph_ids, "paragraph IDs")
            if len(paragraph_ids) != len(paragraphs) or seen_paragraph_ids & explicit:
                raise ValueError("Duplicate or misaligned health paragraph IDs")
            seen_paragraph_ids |= explicit
        for i, (p, refs) in enumerate(zip(paragraphs, bindings)):
            if not isinstance(p, str) or not plain(p):
                raise ValueError("Empty health paragraph")
            ref_ids = distinct(refs, "paragraph claim refs")
            if not ref_ids <= set(claims):
                raise ValueError("Unknown health paragraph claim")
            bound = []
            for claim_id in sorted(ref_ids):
                c = claims[claim_id]
                if c.get("status") != "verified" or not plain(c.get("claim")):
                    raise ValueError("Invalid upstream health claim")
                source_ids = distinct(c.get("source_ids"), "claim source IDs")
                if not source_ids <= set(sources):
                    raise ValueError("Unknown health claim source")
                outside = sorted(source_ids - sec_source)
                issues = ["independent_factual_and_clinical_scope_review_required",
                          "canonical_identity_not_approved", "rights_not_approved"]
                if outside:
                    issues.append("claim_sources_absent_from_section_scope")
                    mismatched += 1
                bound.append({"claim_id": claim_id, "claim_sha256": hashlib.sha256(plain(c["claim"]).encode()).hexdigest(),
                              "upstream_classification": c.get("classification"),
                              "sources": [evidence[s] for s in sorted(source_ids)],
                              "section_declared_source_ids": sorted(sec_source),
                              "source_ids_outside_section_scope": outside, "issues": issues})
            key = f"{section_id}:p{i+1}"
            records[key] = {
                "candidate_trace": {"type": "health_claim_bound_paragraph", "source_claim_ids": sorted(ref_ids),
                                    "text_sha256": hashlib.sha256(plain(p).encode()).hexdigest(),
                                    "source_paragraph_id": paragraph_ids[i] if paragraph_ids is not None else None},
                "pending_claim_sources": bound,
                "safety_scope": "general_non_individualizing_review_only",
            }
    descriptor = {"schema": HEALTH_MODULE_SCHEMA, "revision": revision, "chapter_id": cid,
                  "claim_ledger": {"path": ledger_path, "sha256": hashlib.sha256(registry_raw).hexdigest()},
                  "chapter_descriptor": {"path": chapter_path, "sha256": hashlib.sha256(chapter_descriptor_raw).hexdigest()},
                  "safety_contract": {"path": HEALTH_SAFETY_PATH, "sha256": hashlib.sha256(safety_raw).hexdigest()},
                  "paragraph_count": len(records), "claim_source_scope_mismatches": mismatched,
                  "scope": "pending_general_health_education_review_only"}
    return descriptor, records


PHILOSOPHY_ARTICLE_SCHEMA = "history_go_fagverk_filosofi_article_v1"
PHILOSOPHY_ARTICLE_INDEX = "data/fagverk/filosofi/filosofi_article_registry_v1.json"
PHILOSOPHY_SOURCE_REGISTRY = "data/fagverk/filosofi/filosofi_sources_v1.json"


def philosophy_article_pending(raw, path, revision, registry_raw, source_registry_raw, chapter_descriptor_raw=None):
    """Preserve existing philosophy claim identities, without importing argument prose.

    The article index provides identity and source scope, not claim-specific
    evidence locators. Sections lack explicit paragraph-to-claim bindings.
    In particular, reconstructed positions and objections are not facts merely
    because the article's editorial status says complete.
    """
    if (not re.fullmatch(r"data/fagverk/filosofi/articles/em_filosofi_[a-z0-9_]+\.json", path)
            or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or registry_raw is None or source_registry_raw is None):
        raise ValueError("Pinned Philosophy article, article index and source registry required")
    article, index, registry = map(json.loads, (raw, registry_raw, source_registry_raw))
    if (article.get("schema") != PHILOSOPHY_ARTICLE_SCHEMA
            or article.get("subject_id") != "filosofi"
            or index.get("schema") != "history_go_fagverk_filosofi_article_registry_v1"
            or index.get("subject_id") != "filosofi"
            or index.get("sources_file") != PHILOSOPHY_SOURCE_REGISTRY
            or registry.get("schema") != "history_go_fagverk_filosofi_sources_v1"
            or registry.get("subject_id") != "filosofi"):
        raise ValueError("Philosophy article/index/source identity mismatch")

    def unique_ids(items, label):
        if (not isinstance(items, list) or not items
                or any(not isinstance(x, str) or not x or x != x.strip() for x in items)
                or len(items) != len(set(items))):
            raise ValueError("Invalid Philosophy " + label)
        return set(items)

    def indexed(items, label):
        if not isinstance(items, list) or not items or any(not isinstance(x, dict) for x in items):
            raise ValueError("Missing Philosophy " + label)
        unique_ids([x.get("id") for x in items], label + " IDs")
        return {x["id"]: x for x in items}

    article_id = article.get("id")
    meta = indexed(index.get("articles"), "articles").get(article_id)
    if (not meta or meta.get("file") != path or not path.endswith("/" + article_id + ".json")
            or any(meta.get(x) != article.get(x) for x in ("title", "domain_id", "editorial_quality"))):
        raise ValueError("Philosophy article identity not in pinned index")
    owners = [x for x in indexed(index.get("chapters"), "chapters").values()
              if article_id in x.get("article_ids", [])]
    if (len(owners) != 1 or owners[0].get("primary_domain_id") != article.get("domain_id")
            or article_id not in owners[0].get("emne_ids", [])):
        raise ValueError("Philosophy article chapter ownership mismatch")
    source_ids = unique_ids(article.get("source_ids"), "article source IDs")
    if source_ids != unique_ids(meta.get("source_ids"), "index source IDs"):
        raise ValueError("Philosophy article source scope mismatch")
    sources = indexed(registry.get("sources"), "sources")
    if not source_ids <= set(sources):
        raise ValueError("Philosophy article references absent source")
    evidence = {}
    for sid in sorted(source_ids):
        row = sources[sid]
        url = row.get("url")
        if not isinstance(url, str):
            raise ValueError("Missing Philosophy source URL")
        u = urlparse(url)
        if (u.scheme != "https" or not u.hostname or u.username is not None
                or u.password is not None or any(c.isspace() for c in url)):
            raise ValueError("Unsafe Philosophy source URL")
        fields = ("title", "publisher", "kind", "access", "use")
        if any(not isinstance(row.get(k), str) or not row[k].strip() for k in fields):
            raise ValueError("Incomplete Philosophy source metadata")
        evidence[sid] = {"source_id": sid, "url": url, **{k: row[k] for k in fields}}
    claims = indexed(article.get("claims"), "claims")
    if meta.get("claim_count") != len(claims):
        raise ValueError("Philosophy article claim count mismatch")
    permitted_types = {"problem_framing", "position_reconstruction", "concept_distinction",
                       "rival_position", "source_boundary", "philosophical_argument",
                       "historical_position", "methodological", "limitation"}
    records = {}
    bundles = set()
    for cid, claim in claims.items():
        if not cid.startswith(article_id + "_claim_") or claim.get("type") not in permitted_types:
            raise ValueError("Philosophy claim ownership or type mismatch")
        text = plain(claim.get("text"))
        if not text:
            raise ValueError("Empty Philosophy claim")
        refs = unique_ids(claim.get("source_ids"), "claim source IDs")
        if not refs <= source_ids:
            raise ValueError("Philosophy claim escapes article source scope")
        bundles.add(tuple(sorted(refs)))
        records[cid] = {
            "candidate_trace": {"type": "philosophy_article_claim",
                                "source_claim_ids": [cid],
                                "claim_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                                "paragraph_bindings": []},
            "claim_type": claim["type"],
            "pending_claim_sources": [{"claim_id": cid,
                "sources": [evidence[x] for x in sorted(refs)],
                "issues": ["claim_specific_locator_required", "independent_factual_or_argument_review_required",
                           "canonical_identity_not_approved", "rights_not_approved"]}],
        }
    area_alignment = {"status": "not_checked", "reason": "pinned_chapter_descriptor_not_supplied"}
    if chapter_descriptor_raw is not None:
        chapter = json.loads(chapter_descriptor_raw)
        owner = owners[0]
        owner_path = "data/fagverk/filosofi/chapters/" + owner["id"] + ".json"
        if (not isinstance(chapter, dict)
                or chapter.get("schema") != "history_go_fagverk_filosofi_chapter_v1"
                or chapter.get("subject_id") != "filosofi" or chapter.get("id") != owner["id"]
                or owner.get("file") != owner_path or chapter.get("domain_id") != article.get("domain_id")
                or unique_ids(chapter.get("article_ids"), "chapter article IDs") != unique_ids(owner.get("article_ids"), "indexed chapter article IDs")
                or unique_ids(chapter.get("emne_ids"), "chapter topic IDs") != unique_ids(owner.get("emne_ids"), "indexed chapter topic IDs")):
            raise ValueError("Philosophy chapter descriptor identity mismatch")
        area_ids = unique_ids(chapter.get("claim_ids"), "chapter claim IDs")
        prefix = article_id + "_claim_"
        scoped = {c for c in area_ids if c.startswith(prefix)}
        article_only = sorted(set(claims) - scoped)
        chapter_only = sorted(scoped - set(claims))
        area_alignment = {
            "status": "discrepancy_pending_resolution" if article_only or chapter_only else "exact_id_alignment",
            "chapter": {"path": owner_path, "sha256": hashlib.sha256(chapter_descriptor_raw).hexdigest()},
            "article_only_claim_ids": article_only, "chapter_only_claim_ids": chapter_only,
            "exact_shared_claim_ids": sorted(scoped & set(claims)),
            "alias_allocated": False, "canonical_write": False}
        for cid, record in records.items():
            record["area_claim_binding"] = "present" if cid in scoped else "article_only_pending_review"
            if cid not in scoped:
                record["pending_claim_sources"][0]["issues"].append("chapter_claim_reference_mismatch")
    sections = indexed(article.get("sections"), "sections")
    paragraph_count = 0
    for s in sections.values():
        paragraphs = s.get("paragraphs")
        if (not isinstance(paragraphs, list) or not paragraphs
                or any(not isinstance(p, str) or not plain(p) for p in paragraphs)):
            raise ValueError("Invalid Philosophy paragraph inventory")
        paragraph_count += len(paragraphs)
    descriptor = {"schema": PHILOSOPHY_ARTICLE_SCHEMA, "revision": revision,
                  "article_id": article_id, "chapter_id": owners[0]["id"],
                  "article_index": {"path": PHILOSOPHY_ARTICLE_INDEX,
                                    "sha256": hashlib.sha256(registry_raw).hexdigest()},
                  "source_registry": {"path": PHILOSOPHY_SOURCE_REGISTRY,
                                      "sha256": hashlib.sha256(source_registry_raw).hexdigest()},
                  "area_claim_alignment": area_alignment,
                  "claim_count": len(records), "paragraphs_held_without_explicit_claim_binding": paragraph_count,
                  "all_claims_share_one_source_bundle": len(bundles) == 1,
                  "canonical_definition_held": True, "upstream_editorial_status": article.get("editorial_quality"),
                  "scope": "pending_claim_review_only"}
    return descriptor, records


RELIGION_ARTICLE_SCHEMA="history_go_religion_topic_article_v1"
RELIGION_SOURCE_REGISTRY="data/fag/religion/kilder_religion_canonical_v1.json"

def religion_article_pending(raw,path,revision,registry_raw,source_registry_raw,registry_path):
    """Preserve the existing article-backed facts for review, not retrieval/training.

    The article and scoped ledger are pinned inputs, as in the existing
    Fagverk adapter. No claim is assigned a fresh Knowledge identity, nor is
    the upstream editorial review treated as factual or rights approval.
    """
    parts=PurePosixPath(path).parts
    if (len(parts)!=5 or parts[:4]!=("data","fagverk","religion","emneartikler")
            or not re.fullmatch(r"[a-z0-9_]+\.json",parts[-1])
            or not re.fullmatch(r"[0-9a-f]{40}",revision)
            or registry_raw is None or source_registry_raw is None
            or not isinstance(registry_path,str)
            or not re.fullmatch(r"data/fagverk/religion/[a-z0-9-]+/claims\.json",registry_path)):
        raise ValueError("Pinned religion article, area ledger and canonical source registry required")
    article=json.loads(raw);ledger=json.loads(registry_raw);registry=json.loads(source_registry_raw)
    if not all(isinstance(x,dict) for x in (article,ledger,registry)):
        raise ValueError("Invalid religion source objects")
    topic=article.get("topic_id");area=article.get("area_id")
    if (article.get("schema")!=RELIGION_ARTICLE_SCHEMA or article.get("subject_id")!="religion"
            or not isinstance(topic,str) or topic+".json"!=parts[-1]
            or not isinstance(area,str) or not area or article.get("article_status")!="complete"
            or ledger.get("schema")!="history_go_religion_topic_claims_v1"
            or ledger.get("subject_id")!="religion" or ledger.get("area_id")!=area
            or registry.get("schema")!="history_go_religion_source_registry_v1"
            or registry.get("subject_id")!="religion"):
        raise ValueError("Religion article/ledger identity mismatch")
    def ids(values,label):
        if (not isinstance(values,list) or not values or
                any(not isinstance(x,str) or not x or x.strip()!=x for x in values)
                or len(values)!=len(set(values))):
            raise ValueError("Invalid or duplicate "+label)
        return values
    if registry_path not in ids(registry.get("source_documents"),"registry document paths"):
        raise ValueError("Religion area ledger not listed by canonical source registry")
    def index(rows,label):
        if not isinstance(rows,list) or not rows or any(not isinstance(r,dict) for r in rows):
            raise ValueError("Invalid "+label+" rows")
        keys=ids([r.get("id") for r in rows],label+" IDs")
        return dict(zip(keys,rows))
    sources=index(ledger.get("sources"),"source");claims=index(ledger.get("claims"),"claim")
    source_ids=set(ids(article.get("source_ids"),"article sources"))
    claim_ids=set(ids(article.get("claim_ids"),"article claims"))
    if source_ids-set(sources) or claim_ids!={k for k,v in claims.items() if v.get("topic_id")==topic}:
        raise ValueError("Religion claim/source scope mismatch")
    source_meta={}
    for sid,row in sources.items():
        url=row.get("url")
        if not isinstance(url,str):
            raise ValueError("Missing religion source URL")
        parsed=urlparse(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None or any(c.isspace() for c in url):
            raise ValueError("Unsafe religion source URL")
        fields=("publisher","author","title","type","source_location")
        if any(not isinstance(row.get(k),str) or not row[k].strip() for k in fields):
            raise ValueError("Missing religion source provenance")
        source_meta[sid]={"source_id":sid,"url":url,**{k:row[k] for k in fields}}
    def digest(text):
        return hashlib.sha256(plain(text).encode("utf-8")).hexdigest()
    sections={cid:[] for cid in claim_ids}
    excluded=0
    for field,text_key in (("theories_researchers_and_findings","content"),("documented_cases_or_teaching_scenarios","analysis")):
        rows=article.get(field)
        if not isinstance(rows,list) or not rows:raise ValueError("Missing religion section rows")
        for i,row in enumerate(rows):
            local_claims=ids(row.get("claim_ids"),"section claims")
            local_sources=ids(row.get("source_ids"),"section sources")
            if set(local_claims)-claim_ids or set(local_sources)-source_ids:
                raise ValueError("Religion section escapes article claim/source scope")
            if field=="documented_cases_or_teaching_scenarios":
                if row.get("case_status") not in ("documented_method_case","analytical_teaching_scenario"):
                    raise ValueError("Unmarked religion case")
                if row["case_status"]=="analytical_teaching_scenario":
                    excluded+=1
                    continue
            for cid in local_claims:
                sections[cid].append({"field":field,"index":i,"text_sha256":digest(row[text_key]),
                                      "section_source_ids":local_sources})
    result={}
    for cid in sorted(claim_ids):
        c=claims[cid];refs=ids(c.get("source_ids"),"claim sources")
        if set(refs)-source_ids:raise ValueError("Religion claim escapes article source scope")
        if not isinstance(c.get("claim"),str) or not c["claim"].strip():
            raise ValueError("Missing religion claim")
        result[cid]={"title":clean(article["title"]),"source_topic_id":topic,"source_area_id":area,
          "candidate_trace":{"type":"religion_article_claim","source_claim_ids":[cid],
            "claim_sha256":digest(c["claim"]),"article_sections":sections[cid]},
          "pending_claim_sources":[{"claim_id":cid,"sources":[source_meta[i] for i in sorted(refs)],
               "issues":["independent_factual_review_required","canonical_identity_not_approved","rights_not_approved"]}]}
    descriptor={"schema":RELIGION_ARTICLE_SCHEMA,"revision":revision,"topic_id":topic,"area_id":area,
       "area_ledger":{"path":registry_path,"sha256":hashlib.sha256(registry_raw).hexdigest()},
       "source_registry":{"path":RELIGION_SOURCE_REGISTRY,"sha256":hashlib.sha256(source_registry_raw).hexdigest()},
       "claim_count":len(result),"analytical_cases_held":excluded,
       "review_only":True,"training_allowed":False,"local_retrieval_allowed":False,"canonical_write":False}
    return descriptor,result



PSYCHOLOGY_ARTICLE_SCHEMA = "history_go_psykologi_topic_article_v1"
PSYCHOLOGY_CHAPTER_BY_DOMAIN = {
    "fagtradisjoner_teori_sinnet": "fagtradisjoner-teori-og-sinnet",
    "kognisjon_folelser_atferd": "kognisjon-folelser-og-atferd",
    "utvikling_oppvekst_laring": "utvikling-oppvekst-og-laring",
    "sosialpsykologi_normalitet_stigma": "sosialpsykologi-normalitet-og-stigma",
    "psykisk_helse_institusjoner_behandling": "psykisk-helse-institusjoner-og-behandling",
    "traume_krise_resiliens_omsorg": "traume-krise-resiliens-og-omsorg",
}


def is_psychology_article_path(path):
    return isinstance(path, str) and re.fullmatch(
        r"data/fagverk/psykologi/emneartikler/em_psy_[a-z0-9_]+\.json", path) is not None


def psychology_article_pending(raw, path, revision, ledgers):
    """Review real article-level claim references across all six pinned ledgers.

    The source owner is the original chapter. A topic can reuse a claim from
    a neighbor without rewriting either ID. Article prose without explicit
    bindings is held; educational scenarios are not observations or facts.
    """
    if (not is_psychology_article_path(path) or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or not isinstance(ledgers, dict)
            or set(ledgers) != set(PSYCHOLOGY_CHAPTER_BY_DOMAIN.values())):
        raise ValueError("Pinned psychology article and all six chapter ledgers required")
    article = json.loads(raw)
    if not isinstance(article, dict):
        raise ValueError("Expected psychology article object")
    topic = article.get("emne_id")
    domain = article.get("domain_id")
    if (article.get("schema") != PSYCHOLOGY_ARTICLE_SCHEMA or article.get("subject_id") != "psykologi"
            or not isinstance(topic, str) or path.rsplit("/", 1)[1] != topic + ".json"
            or domain not in PSYCHOLOGY_CHAPTER_BY_DOMAIN or article.get("article_status") != "complete"):
        raise ValueError("Psychology article identity or status mismatch")

    def ids(values, label, allow_empty=False):
        if (not isinstance(values, list) or (not values and not allow_empty)
                or any(not isinstance(x,str) or not x or x != x.strip() for x in values)
                or len(values) != len(set(values))):
            raise ValueError("Invalid or duplicate " + label)
        return values
    def index(rows, label):
        if not isinstance(rows, list) or not rows or any(not isinstance(x,dict) for x in rows):
            raise ValueError("Invalid " + label)
        return dict(zip(ids([x.get("id") for x in rows], label+" IDs"), rows))
    def digest(value):
        return hashlib.sha256(plain(value).encode("utf-8")).hexdigest()

    claims = {}
    global_sources = {}
    sources_by_chapter = {}
    manifests = []
    for chapter, data in sorted(ledgers.items()):
        if not isinstance(data, bytes):
            raise ValueError("Psychology ledger must be pinned raw bytes")
        obj = json.loads(data)
        if (not isinstance(obj, dict) or obj.get("schema") != "history_go_fagverk_chapter_claims_v1"
                or obj.get("subject_id") != "psykologi" or obj.get("chapter_id") != chapter):
            raise ValueError("Psychology ledger chapter identity mismatch: "+chapter)
        sources = index(obj.get("sources"), "source")
        sources_by_chapter[chapter] = sources
        for sid, row in sources.items():
            for f in ("url","label","publisher","type","source_location"):
                if not isinstance(row.get(f),str) or not row[f].strip():
                    raise ValueError("Missing psychology source metadata: "+sid)
            # Reuse the same source ID only for the same document; locators
            # are kept separately in each chapter and are not interchangeable.
            identity = tuple(row.get(f) for f in ("url","label","publisher","type","title"))
            if sid in global_sources and global_sources[sid] != identity:
                raise ValueError("Psychology source ID conflict: "+sid)
            global_sources[sid] = identity
        local_claims = index(obj.get("claims"), "claim")
        for cid, row in local_claims.items():
            if cid in claims:
                raise ValueError("Duplicate psychology claim across ledgers: "+cid)
            refs = ids(row.get("source_ids"), "claim sources")
            if set(refs)-set(sources):
                raise ValueError("Psychology claim missing its owner source: "+cid)
            if not isinstance(row.get("claim"), str) or not row["claim"].strip():
                raise ValueError("Empty psychology claim: "+cid)
            claims[cid]=(chapter,row)
        manifests.append({"chapter_id":chapter,"path":f"data/fagverk/psykologi/{chapter}/claims.json",
                          "sha256":hashlib.sha256(data).hexdigest()})

    declared_claims = set(ids(article.get("claim_ids"),"article claims"))
    declared_sources = set(ids(article.get("source_ids"),"article sources"))
    if declared_claims-set(claims) or declared_sources-set(global_sources):
        raise ValueError("Unresolved psychology article claim or source")
    sections = {cid:[] for cid in declared_claims}
    scenarios = 0
    for field, text_field in (("theories_and_findings","content"),
                              ("models_or_researchers","role"),("examples","analysis")):
        rows=article.get(field)
        if not isinstance(rows,list) or not rows or any(not isinstance(x,dict) for x in rows):
            raise ValueError("Missing psychology article section: "+field)
        for i,row in enumerate(rows):
            local_claims=ids(row.get("claim_ids"),"section claims")
            local_sources=set(ids(row.get("source_ids"),"section sources"))
            if set(local_claims)-declared_claims or local_sources-declared_sources:
                raise ValueError("Psychology section escapes article scope")
            for cid in local_claims:
                if set(claims[cid][1]["source_ids"])-local_sources:
                    raise ValueError("Psychology section omits claim citations")
            if field=="examples":
                if row.get("case_status")!="analytical_teaching_scenario":
                    raise ValueError("Unsupported psychology case type requires review")
                scenarios+=1
                continue
            for cid in local_claims:
                sections[cid].append({"field":field,"index":i,"text_sha256":digest(row[text_field]),
                                     "section_source_ids":sorted(local_sources)})
    results={}
    primary=PSYCHOLOGY_CHAPTER_BY_DOMAIN[domain]
    for cid in sorted(declared_claims):
        chapter,row=claims[cid]
        refs=ids(row.get("source_ids"),"claim sources")
        if set(refs)-declared_sources:raise ValueError("Psychology claim escapes article source scope")
        evidence=[]; issues=["independent_factual_review_required","canonical_identity_not_approved","rights_not_approved"]
        for sid in sorted(refs):
            src=sources_by_chapter[chapter][sid]
            url=src["url"]; parsed=urlparse(url)
            if src["type"]=="internal_place_record":
                if (not url.startswith("data/places/") or not url.endswith(".json")
                        or any(p in ("",".","..") for p in url.split("/")) or "\\" in url
                        or any(c.isspace() for c in url)):
                    raise ValueError("Unsafe internal psychology locator")
                issues.append({"source_id":sid,"reason":"internal_place_reference_requires_review","repository_path":url})
                continue
            if parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None or any(c.isspace() for c in url):
                raise ValueError("Unsafe psychology evidence URL")
            evidence.append({"source_id":sid,**{k:src[k] for k in ("url","label","publisher","type","source_location")}})
        if not sections[cid]:
            issues.append("no_explicit_prose_binding")
        results[cid]={"title":clean(article["title"]),"source_topic_id":topic,"source_domain_id":domain,
            "source_claim_owner_chapter":chapter,"cross_chapter":chapter!=primary,
            "candidate_trace":{"type":"psychology_article_claim","source_claim_ids":[cid],
                "claim_sha256":digest(row["claim"]),"article_sections":sections[cid]},
            "pending_claim_sources":[{"claim_id":cid,"sources":evidence,"issues":issues}]}
    # Include provenance for unbound fields, but do not present them as claims.
    unbound=["definition","background","methods","boundaries_and_disagreements","learning_outcomes","key_questions"]
    unbound_hashes={field:hashlib.sha256(json.dumps(article[field],ensure_ascii=False,sort_keys=True).encode()).hexdigest()
                    for field in unbound}
    descriptor={"schema":PSYCHOLOGY_ARTICLE_SCHEMA,"revision":revision,"topic_id":topic,
        "domain_id":domain,"claim_ledgers":manifests,"global_claim_count":len(claims),
        "global_source_count":len(global_sources),"claim_count":len(results),
        "cross_chapter_claim_count":sum(r["cross_chapter"] for r in results.values()),
        "analytical_cases_held":scenarios,"unbound_fields_held":unbound_hashes,
        "review_only":True,"training_allowed":False,"local_retrieval_allowed":False,"canonical_write":False}
    return descriptor,results


LITERATURE_MODULE_SCHEMA="history_go_literature_foundation_module_v1"
LITERATURE_PACKAGE_PREFIX="data/fag/litteratur/litteraturvitenskap_canonical_v1/"
LITERATURE_MODULE_ROOT=LITERATURE_PACKAGE_PREFIX+"foundation_texts/"

def is_literature_module_path(path):
    return isinstance(path,str) and re.fullmatch(re.escape(LITERATURE_MODULE_ROOT)+r"[a-z0-9_]+/[0-9]{2}-[a-z0-9-]+\.json",path) is not None

def literature_module_pending(raw,path,revision,registry_raw,chapter_descriptor_raw,academic_index_raw):
    """Review the canonical Fagverket literature package, not external literature archives.

    Claim IDs are local to a chapter. The paragraph binds to registered
    citations, but a verified upstream flag does not give rights or
    independent factual approval. This lane is metadata only.
    """
    if (not is_literature_module_path(path) or not re.fullmatch(r"[0-9a-f]{40}",revision)
            or registry_raw is None or chapter_descriptor_raw is None or academic_index_raw is None):
        raise ValueError("Pinned literature module, chapter, claim ledger and index required")
    module=json.loads(raw);chapter=json.loads(chapter_descriptor_raw);ledger=json.loads(registry_raw);index=json.loads(academic_index_raw)
    if not all(isinstance(x,dict) for x in (module,chapter,ledger,index)):
        raise ValueError("Invalid literature document")
    chapter_id=PurePosixPath(path).parent.name
    chapter_path=LITERATURE_MODULE_ROOT+chapter_id+".json";ledger_path=LITERATURE_MODULE_ROOT+chapter_id+"/claims.json"
    if (module.get("schema")!=LITERATURE_MODULE_SCHEMA
            or chapter.get("schema")!="history_go_literature_foundation_chapter_v1"
            or chapter.get("subject")!="litteratur" or chapter.get("id")!=chapter_id
            or chapter.get("claimsFile")!=ledger_path
            or ledger.get("schema")!="history_go_fagverk_claims_v1"
            or ledger.get("subject_id")!="litteratur" or ledger.get("chapter_id")!=chapter_id
            or index.get("schema")!="history_go_literature_scientific_package_v1" or index.get("subject_id")!="litteratur"):
        raise ValueError("Literature module/chapter/ledger identity mismatch")
    def ids(values,label):
        if (not isinstance(values,list) or not values or any(not isinstance(x,str) or not x or x.strip()!=x for x in values)
                or len(values)!=len(set(values))):
            raise ValueError("Invalid or duplicate "+label)
        return values
    def objindex(rows,label):
        if not isinstance(rows,list) or not rows or any(not isinstance(r,dict) for r in rows):
            raise ValueError("Invalid "+label+" rows")
        keys=ids([r.get("id") for r in rows],label+" IDs")
        return dict(zip(keys,rows))
    chapter_paths=ids(index.get("files",{}).get("foundation_chapters"),"indexed chapter paths")
    if chapter_path.removeprefix(LITERATURE_PACKAGE_PREFIX) not in chapter_paths:
        raise ValueError("Literature chapter is not present in canonical index")
    module_paths=ids(chapter.get("moduleFiles"),"chapter module paths")
    if path not in module_paths or any(not is_literature_module_path(p) or PurePosixPath(p).parent.name!=chapter_id for p in module_paths):
        raise ValueError("Module escapes canonical chapter")
    topics=set(ids(chapter.get("coverage_topics"),"chapter topics"))
    claims=objindex(ledger.get("claims"),"claim");sources=objindex(ledger.get("sources"),"source")
    if ledger.get("verification_status")!="verified":
        raise ValueError("Unverified literature ledger")
    bound_sources={}
    for sid,row in sources.items():
        url=row.get("url")
        if not isinstance(url,str):raise ValueError("Missing literature source URL")
        parsed=urlparse(url)
        fields=("label","publisher","type","source_location")
        if (parsed.scheme!="https" or not parsed.hostname or parsed.username is not None or parsed.password is not None
                or any(c.isspace() for c in url) or any(not isinstance(row.get(k),str) or not row[k].strip() for k in fields)):
            raise ValueError("Invalid literature source provenance")
        bound_sources[sid]={"source_id":sid,"url":url,**{k:row[k] for k in fields}}
    sections=objindex(module.get("sections"),"section")
    result={};used=set()
    def sh(text):return hashlib.sha256(plain(text).encode("utf-8")).hexdigest()
    for sid,section in sections.items():
        if section.get("coverageTopic") not in topics or section.get("editorialStatus")!="editorial_ready_v1":
            raise ValueError("Literature section escapes chapter topic or status")
        paras,refs=section.get("paragraphs"),section.get("paragraphClaimIds")
        if not isinstance(paras,list) or not paras or not isinstance(refs,list) or len(paras)!=len(refs):
            raise ValueError("Literature paragraph/claim arrays must align")
        for i,(paragraph,claim_ids) in enumerate(zip(paras,refs)):
            claim_ids=ids(claim_ids,"paragraph claim IDs")
            evidence=[]
            for cid in claim_ids:
                c=claims.get(cid)
                if (not c or c.get("status")!="verified" or not isinstance(c.get("claim"),str) or not c["claim"].strip()):
                    raise ValueError("Unresolved literature claim "+cid)
                source_ids=ids(c.get("source_ids"),"claim source IDs")
                if set(source_ids)-set(sources):raise ValueError("Unresolved literature source")
                evidence.append({"claim_id":cid,"claim_sha256":sh(c["claim"]),
                  "scoped_claim_key":chapter_id+":"+cid,"sources":[bound_sources[x] for x in sorted(source_ids)],
                  "issues":["independent_factual_review_required","canonical_identity_not_approved","rights_not_approved"]})
                used.add(cid)
            if not isinstance(paragraph,str) or not paragraph.strip():raise ValueError("Empty literature paragraph")
            key=f"{sid}:p{i+1}"
            result[key]={"title":clean(section.get("title","")),"source_chapter_id":chapter_id,"source_topic_id":section["coverageTopic"],
                "candidate_trace":{"type":"literature_foundation_paragraph","source_claim_ids":claim_ids,"paragraph_sha256":sh(paragraph)},
                "pending_claim_sources":evidence}
    excluded=sum(len(module.get(k,[])) for k in ("workedExamples","commonMisconceptions"))
    descriptor={"schema":LITERATURE_MODULE_SCHEMA,"chapter_id":chapter_id,"revision":revision,
        "chapter_descriptor":{"path":chapter_path,"sha256":hashlib.sha256(chapter_descriptor_raw).hexdigest()},
        "area_ledger":{"path":ledger_path,"sha256":hashlib.sha256(registry_raw).hexdigest()},
        "academic_index":{"path":LITERATURE_PACKAGE_PREFIX+"index.json","sha256":hashlib.sha256(academic_index_raw).hexdigest()},
        "paragraph_count":len(result),"scoped_claim_count":len(used),"worked_examples_and_misconceptions_held":excluded,
        "review_only":True,"training_allowed":False,"local_retrieval_allowed":False,"canonical_write":False}
    return descriptor,result


FILM_ROOT = "data/fagverk/film_tv/"
FILM_INDEX = "data/fagverk/fagverk_registry.json"
FILM_LEGACY_ANCHORS = {"kinoer-visningssteder-og-publikum", "produksjon-studio-og-filmarbeid"}
FILM_SINGLE_REF_CHAPTERS = {"location-produksjon-og-stedsetikk", "arkiv-bevaring-tilgang-og-autentisitet"}
FILM_RESOLUTIONS = {"verified_as_planned", "verified_after_scope_rewrite",
                    "verified_after_scope_narrowing", "verified_after_case_narrowing"}


def is_film_source_path(path):
    return isinstance(path, str) and path.startswith(FILM_ROOT)


def is_film_module_document(doc):
    """Recognize the actual Film module shape even when the review marker is absent."""
    if not isinstance(doc, dict) or not isinstance(doc.get("sections"), list):
        return False
    if doc.get("subject_id") == "film_tv":
        return True
    return any(isinstance(s, dict) and (
        str(s.get("id", "")).startswith(("ftv-kvp-", "ftv-psf-"))
        or (isinstance(s.get("emne_ids"), list)
            and any(isinstance(t, str) and t.startswith("em_film_tv_") for t in s["emne_ids"])))
        for s in doc["sections"])


def film_module_pending(raw, path, revision, registry_raw, chapter_descriptor_raw, index_raw):
    """Review authentic Film & TV Fagverket modules from the existing register.

    Legacy anchors have no section-topic tags. Two later chapters use one
    scalar claim reference per paragraph. Neither shape implies a missing
    topic or creates an approved Knowledge identity. No prose is exported.
    """
    parts = PurePosixPath(path).parts
    if (not is_film_source_path(path) or len(parts) != 5
            or parts[:3] != ("data", "fagverk", "film_tv")
            or not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+\.json", parts[-1])
            or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or registry_raw is None or chapter_descriptor_raw is None or index_raw is None):
        raise ValueError("Pinned Film module, chapter, claim ledger and Fagverket index required")
    module, chapter, ledger, index = [json.loads(x) for x in
        (raw, chapter_descriptor_raw, registry_raw, index_raw)]
    if not all(isinstance(x, dict) for x in (module, chapter, ledger, index)):
        raise ValueError("Expected Film objects")
    cid = parts[3]
    chapter_path = FILM_ROOT + cid + ".json"
    ledger_path = FILM_ROOT + cid + "/claims.json"
    if (chapter.get("schema") != "history_go_fagverk_chapter_v1"
            or chapter.get("subject_id") != "film_tv" or chapter.get("id") != cid
            or chapter.get("chapter_id", cid) != cid or chapter.get("claimsFile") != ledger_path
            or ledger.get("schema") != "history_go_fagverk_chapter_claims_v1"
            or ledger.get("subject_id") != "film_tv" or ledger.get("chapter_id") != cid
            or module.get("subject_id", "film_tv") != "film_tv"
            or module.get("chapter_id", cid) != cid
            or index.get("schema") != "history_go_fagverk_registry_v1"):
        raise ValueError("Film module/chapter/ledger identity mismatch")

    def ids(values, label):
        if (not isinstance(values, list) or not values or
                any(not isinstance(x, str) or not x or x.strip() != x for x in values)
                or len(values) != len(set(values))):
            raise ValueError("Invalid or duplicate Film " + label)
        return values

    def rows(values, label):
        if not isinstance(values, list) or not values or any(not isinstance(r, dict) for r in values):
            raise ValueError("Invalid Film " + label + " rows")
        keys = ids([r.get("id") for r in values], label + " IDs")
        return dict(zip(keys, values))

    subject = index.get("subjects", {}).get("film_tv", {})
    registered = rows(subject.get("chapters"), "registered chapters")
    owner = registered.get(cid, {})
    topics = set(ids(chapter.get("emne_ids"), "chapter topics"))
    if (owner.get("file") != chapter_path or owner.get("claimsFile") != ledger_path
            or owner.get("primary_domain_id", owner.get("primaryDomainId")) != chapter.get("primary_domain_id")
            or any(not t.startswith("em_film_tv_") for t in topics)):
        raise ValueError("Film chapter is not the indexed owner")
    paths = ids(chapter.get("moduleFiles"), "chapter module paths")
    index_topics_missing = "emne_ids" not in owner
    if index_topics_missing:
        # Authentic last chapter is indexed by exact module paths and the
        # camelCase domain field, but its 12 topic IDs are absent in the index.
        # Preserve the discrepancy rather than manufacturing index evidence.
        if (cid != "kulturarv-kanon-stjerner-og-minne"
                or ids(owner.get("moduleFiles"), "indexed module paths") != paths
                or owner.get("sourceBriefFile") != ledger.get("sourceBriefFile")):
            raise ValueError("Film indexed topic ownership is missing")
    elif set(ids(owner.get("emne_ids"), "indexed chapter topics")) != topics:
        raise ValueError("Film indexed topic ownership mismatch")
    if path not in paths or any(PurePosixPath(x).parent.as_posix() != FILM_ROOT + cid
                              or not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+\.json", PurePosixPath(x).name)
                              for x in paths):
        raise ValueError("Film module is not owned by chapter")

    anchor = cid in FILM_LEGACY_ANCHORS
    if anchor and chapter.get("legacyAliasReaudit", {}).get("status") != "complete":
        raise ValueError("Film legacy anchor has no completed re-audit")
    if not anchor:
        brief = ledger.get("sourceBriefFile")
        if (not isinstance(brief, str) or not re.fullmatch(r"data/fag/TV_og_Film/[a-zA-Z0-9_-]+\.json", brief)
                or chapter.get("sourceBriefFile", brief) != brief):
            raise ValueError("Film planned chapter brief mismatch")
    claims = rows(ledger.get("claims"), "claims")
    sources = rows(ledger.get("sources"), "sources")
    provenance = {}
    for sid, row in sources.items():
        url = row.get("url")
        fields = ("label", "publisher", "type", "source_location")
        if not isinstance(url, str):
            raise ValueError("Missing Film source URL")
        parsed = urlparse(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or any(c.isspace() for c in url)
                or any(not isinstance(row.get(k), str) or not row[k].strip() for k in fields)):
            raise ValueError("Unsafe or incomplete Film source provenance")
        provenance[sid] = {"source_id": sid, "url": url, **{k: row[k] for k in fields}}
    sections = rows(module.get("sections"), "sections")
    result, used, seen_topics = {}, set(), set()
    scalar_count = 0
    def digest(value):
        # Preserve the actual Unicode text bytes, not normalized reconstructions.
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Empty Film text")
        return hashlib.sha256(value.encode("utf-8")).hexdigest()
    for sid, section in sections.items():
        topic_ids = section.get("emne_ids", [])
        if topic_ids or not anchor:
            topic_ids = ids(topic_ids, "section topics")
            if set(topic_ids) - topics or set(topic_ids) & seen_topics:
                raise ValueError("Film section has a foreign or duplicate topic")
            seen_topics.update(topic_ids)
        paragraphs, references = section.get("paragraphs"), section.get("paragraphClaimIds")
        if (not isinstance(paragraphs, list) or not paragraphs or not isinstance(references, list)
                or len(paragraphs) != len(references)):
            raise ValueError("Film paragraph/claim alignment")
        for i, (paragraph, refs) in enumerate(zip(paragraphs, references)):
            if isinstance(refs, str):
                if cid not in FILM_SINGLE_REF_CHAPTERS:
                    raise ValueError("Unexpected Film scalar reference")
                refs = [refs]
                scalar_count += 1
            refs = ids(refs, "paragraph claim IDs")
            evidence = []
            for claim_id in refs:
                claim = claims.get(claim_id)
                if (not claim or claim.get("status") != "verified"
                        or sid not in ids(claim.get("used_in"), "claim section bindings")
                        or (not anchor and claim.get("plan_resolution") not in FILM_RESOLUTIONS)):
                    raise ValueError("Film claim is unresolved or belongs to another section: " + claim_id)
                srcs = ids(claim.get("source_ids"), "claim source IDs")
                if set(srcs) - set(provenance):
                    raise ValueError("Unknown Film claim source")
                evidence.append({"claim_id": claim_id, "claim_sha256": digest(claim.get("claim")),
                    "scoped_claim_key": cid + ":" + claim_id,
                    "plan_resolution": claim.get("plan_resolution"),
                    "sources": [provenance[t] for t in sorted(srcs)],
                    "issues": ["independent_factual_review_required", "rights_not_approved",
                               "canonical_identity_not_approved"]})
                used.add(claim_id)
            result[sid + ":p" + str(i+1)] = {
                "title": clean(section["title"]), "source_chapter_id": cid, "source_topic_ids": topic_ids,
                "candidate_trace": {"type": "film_fagverk_paragraph", "source_claim_ids": refs,
                                   "source_section_id": sid, "paragraph_index": i,
                                   "paragraph_sha256": digest(paragraph)},
                "pending_claim_sources": evidence}
    held = sum(len(module.get(k, [])) for k in
               ("concepts", "workedExamples", "selfCheck", "commonMisconceptions", "applicationTasks", "protocols"))
    descriptor = {
        "chapter_id": cid, "revision": revision, "anchor_without_fabricated_topic_ids": anchor,
        "chapter_descriptor": {"path": chapter_path, "sha256": hashlib.sha256(chapter_descriptor_raw).hexdigest()},
        "area_ledger": {"path": ledger_path, "sha256": hashlib.sha256(registry_raw).hexdigest()},
        "academic_index": {"path": FILM_INDEX, "sha256": hashlib.sha256(index_raw).hexdigest()},
        "paragraph_count": len(result), "scoped_claim_count": len(used),
        "scalar_reference_count": scalar_count, "other_learning_items_held": held,
        "indexed_topic_binding_missing": index_topics_missing,
        "topic_owner_resolution": "canonical_chapter_fallback" if index_topics_missing else "registry_and_chapter",
        "review_only": True, "training_allowed": False, "local_retrieval_allowed": False, "canonical_write": False}
    return descriptor, result


# Deliberately bounded to the reviewed existing Næringsliv chapter. Other
# chapters have their own legacy conventions and require separate inspection.
NAERING_WORK_CHAPTER = "arbeid-produksjon-verdiskaping"
NAERING_WORK_ROOT = "data/fagverk/naeringsliv/" + NAERING_WORK_CHAPTER
NAERING_WORK_PATHS = {
    NAERING_WORK_ROOT + "/01-grunnlag.json": "arbeid-grunnlag-",
    NAERING_WORK_ROOT + "/02-fordypning.json": "arbeid-fordypning-",
    NAERING_WORK_ROOT + "/03-anvendelse.json": "arbeid-anvendelse-",
}
NAERING_WORK_SECTIONS = {prefix + str(n) for prefix in NAERING_WORK_PATHS.values()
                         for n in (1, 2, 3)}


def is_naeringsliv_work_path(path):
    return isinstance(path, str) and path.startswith(NAERING_WORK_ROOT + "/")


def is_naeringsliv_work_document(doc):
    """Recognize actual legacy work chapter content even without a review tag."""
    if not isinstance(doc, dict) or not isinstance(doc.get("sections"), list):
        return False
    for section in doc["sections"]:
        if not isinstance(section, dict):
            continue
        if isinstance(section.get("id"), str) and section["id"] in NAERING_WORK_SECTIONS:
            return True
        refs = section.get("paragraphClaimIds")
        if isinstance(refs, list) and any(isinstance(row, list)
                and any(isinstance(cid, str) and re.fullmatch(r"arbeid-[0-9]{2}", cid)
                        for cid in row) for row in refs):
            return True
    return False


def naeringsliv_work_pending(raw, path, revision, registry_raw, chapter_descriptor_raw, index_raw):
    """Inventory existing claims-v1 chapter for editorial review only.

    An upstream verified status, a source locator, and a paragraph/claim hint
    are separate observations. Missing used_in bindings remain explicit holds.
    No alias to registered_claim_chain and no approved fact identity creation.
    """
    if (path not in NAERING_WORK_PATHS or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or any(x is None for x in (registry_raw, chapter_descriptor_raw, index_raw))):
        raise ValueError("Expected pinned Næringsliv module, chapter, claims-v1 ledger and index")
    module, ledger, chapter, index = map(json.loads, (raw, registry_raw, chapter_descriptor_raw, index_raw))
    if not all(isinstance(x, dict) for x in (module, ledger, chapter, index)):
        raise ValueError("Expected Næringsliv objects")
    cid = NAERING_WORK_CHAPTER
    ledger_path = NAERING_WORK_ROOT + "/claims.json"
    chapter_path = NAERING_WORK_ROOT + ".json"
    if (chapter.get("schema") != "history_go_fagverk_chapter_v1"
            or chapter.get("subject_id") != "naeringsliv" or chapter.get("id") != cid
            or chapter.get("chapter_id") != cid or chapter.get("claimsFile") != ledger_path
            or chapter.get("primary_domain_id") != "arbeid_produksjon_verdiskaping"
            or chapter.get("claimTraceRequired") is not True
            or ledger.get("schema") != "history_go_fagverk_claims_v1"
            or ledger.get("subject_id") != "naeringsliv" or ledger.get("chapter_id") != cid
            or module.get("schema") is not None
            or module.get("subject_id", "naeringsliv") != "naeringsliv"
            or module.get("chapter_id", cid) != cid
            or index.get("schema") != "history_go_fagverk_registry_v1"):
        raise ValueError("Næringsliv chapter/module/ledger schema or identity mismatch")

    def ids(values, label, *, empty=False):
        if (not isinstance(values, list) or (not values and not empty)
                or any(not isinstance(x, str) or not x or x.strip() != x for x in values)
                or len(set(values)) != len(values)):
            raise ValueError("Invalid or duplicate Næringsliv " + label)
        return values

    def rows(values, label):
        if not isinstance(values, list) or not values or any(not isinstance(x, dict) for x in values):
            raise ValueError("Invalid Næringsliv " + label + " rows")
        keys = ids([x.get("id") for x in values], label + " IDs")
        return dict(zip(keys, values))

    subjects = index.get("subjects")
    if not isinstance(subjects, dict) or not isinstance(subjects.get("naeringsliv"), dict):
        raise ValueError("Missing indexed Næringsliv subject")
    indexed = rows(subjects["naeringsliv"].get("chapters"), "indexed chapters")
    owner = indexed.get(cid, {})
    module_paths = ids(chapter.get("moduleFiles"), "chapter module paths")
    topics = ids(chapter.get("emne_ids"), "chapter topic IDs")
    methods = ids(chapter.get("method_ids"), "chapter method IDs")
    if (set(module_paths) != set(NAERING_WORK_PATHS)
            or owner.get("file") != chapter_path or owner.get("claimsFile") != ledger_path
            or owner.get("primary_domain_id") != chapter["primary_domain_id"]
            or owner.get("claimTraceRequired") is not True
            or ids(owner.get("moduleFiles"), "indexed module paths") != module_paths
            or ids(owner.get("emne_ids"), "indexed topics") != topics
            or ids(owner.get("method_ids"), "indexed methods") != methods
            or any(not x.startswith("em_naering_") for x in topics)
            or any(not x.startswith("met_naering_") for x in methods)):
        raise ValueError("Næringsliv module is not the indexed chapter owner")

    def digest_text(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Empty Næringsliv source text")
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def digest_row(row):
        return hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True,
                                         separators=(",", ":")).encode("utf-8")).hexdigest()

    provenance = {}
    for sid, row in rows(ledger.get("sources"), "sources").items():
        fields = ("label", "publisher", "type", "source_location")
        url = row.get("url")
        if not isinstance(url, str):
            raise ValueError("Missing Næringsliv source URL")
        parsed = urlparse(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or any(c.isspace() for c in url)
                or any(not isinstance(row.get(k), str) or not row[k].strip() for k in fields)):
            raise ValueError("Unsafe or incomplete Næringsliv source provenance")
        provenance[sid] = {"source_id": sid, "url": url, **{k: row[k] for k in fields},
                           "source_row_sha256": digest_row(row),
                           "exact_url_sha256": digest_text(url),
                           "external_source_retrieved": False}

    if path.endswith("/03-anvendelse.json") and "sources" not in module:
        raise ValueError("Missing Næringsliv application module source mirror")
    if "sources" in module:
        mirrors = module["sources"]
        if not isinstance(mirrors, list) or any(not isinstance(x, dict) for x in mirrors):
            raise ValueError("Malformed Næringsliv source mirror")
        mirrored = ids([x.get("source_id") for x in mirrors], "mirrored source IDs")
        if set(mirrored) != set(provenance) or any(
                any(row.get(k) != provenance[row["source_id"]][k] for k in ("url", "label", "type"))
                for row in mirrors):
            raise ValueError("Næringsliv source mirror does not match ledger")

    claims = rows(ledger.get("claims"), "claims")
    # All IDs and source links remain local to the chapter ledger.
    claim_meta = {}
    for local_id, row in claims.items():
        if not re.fullmatch(r"arbeid-[0-9]{2}", local_id):
            raise ValueError("Unexpected Næringsliv claim ID")
        refs = ids(row.get("source_ids"), "claim source IDs")
        if set(refs) - set(provenance):
            raise ValueError("Unknown Næringsliv claim source")
        bindings = ids(row.get("used_in", []), "claim section bindings", empty=True)
        if set(bindings) - NAERING_WORK_SECTIONS:
            raise ValueError("Foreign Næringsliv claim section binding")
        status = row.get("status")
        if not isinstance(status, str) or not status.strip():
            raise ValueError("Missing upstream Næringsliv claim status")
        claim_meta[local_id] = {"claim_id": local_id, "scoped_claim_key": ledger_path + "#" + local_id,
            "claim_sha256": digest_text(row.get("claim")), "claim_row_sha256": digest_row(row),
            "upstream_status": status, "upstream_used_in": bindings,
            "sources": [provenance[sid] for sid in sorted(refs)]}

    prefix = NAERING_WORK_PATHS[path]
    sections = rows(module.get("sections"), "sections")
    if set(sections) != {prefix+str(n) for n in (1, 2, 3)}:
        raise ValueError("Foreign or missing Næringsliv module section")
    result = {}
    used = set()
    missing_bindings = 0
    held_paragraphs = 0
    for sid, section in sections.items():
        paragraphs, refs = section.get("paragraphs"), section.get("paragraphClaimIds")
        if (not isinstance(paragraphs, list) or not paragraphs or not isinstance(refs, list)
                or len(paragraphs) != len(refs)):
            raise ValueError("Næringsliv paragraph/claim alignment")
        if "keyPoints" in section or "keyPointClaimIds" in section:
            points, point_refs = section.get("keyPoints"), section.get("keyPointClaimIds")
            if (not isinstance(points, list) or not isinstance(point_refs, list)
                    or len(points) != len(point_refs)):
                raise ValueError("Næringsliv key point/claim alignment")
            for refs_row in point_refs:
                if set(ids(refs_row, "key point claim IDs")) - set(claims):
                    raise ValueError("Unknown Næringsliv key point claim")
        for i, (paragraph, refs_row) in enumerate(zip(paragraphs, refs)):
            refs_row = ids(refs_row, "paragraph claim IDs")
            evidence = []; paragraph_hold = False
            for local_id in refs_row:
                if local_id not in claim_meta:
                    raise ValueError("Unknown Næringsliv paragraph claim")
                item = claim_meta[local_id]
                issues = ["independent_factual_review_required", "rights_not_approved",
                          "canonical_identity_not_approved"]
                if item["upstream_status"] != "verified":
                    issues.append("upstream_claim_not_verified");paragraph_hold=True
                if sid not in item["upstream_used_in"]:
                    issues.append("missing_used_in_section_binding");missing_bindings+=1;paragraph_hold=True
                evidence.append({**item, "issues": issues})
                used.add(local_id)
            held_paragraphs += int(paragraph_hold)
            if not isinstance(section.get("title"), str) or not section["title"].strip():
                raise ValueError("Missing Næringsliv section title")
            result[sid+":p"+str(i+1)] = {
                "title": clean(section["title"]), "source_chapter_id": cid,
                "candidate_trace": {"type": "naeringsliv_claims_v1_paragraph",
                    "source_claim_ids": refs_row, "source_section_id": sid,
                    "paragraph_index": i, "paragraph_sha256": digest_text(paragraph)},
                "pending_claim_sources": evidence,
                "binding_status": "held_missing_or_unverified_binding" if paragraph_hold else "bound_pending_review"}
    other_held = sum(len(module.get(key, [])) for key in ("concepts", "workedExamples", "selfCheck",
                   "commonMisconceptions", "applicationTasks", "relatedPlaces"))
    other_held += sum(len(section.get("keyPoints", [])) for section in sections.values())
    descriptor = {
        "chapter_id": cid, "revision": revision, "ledger_schema": ledger["schema"],
        "module": {"path": path, "sha256": hashlib.sha256(raw).hexdigest()},
        "chapter_descriptor": {"path": chapter_path, "sha256": hashlib.sha256(chapter_descriptor_raw).hexdigest()},
        "chapter_ledger": {"path": ledger_path, "sha256": hashlib.sha256(registry_raw).hexdigest()},
        "academic_index": {"path": "data/fagverk/fagverk_registry.json", "sha256": hashlib.sha256(index_raw).hexdigest()},
        "source_topic_ids": topics, "source_method_ids": methods,
        "paragraph_count": len(result), "scoped_claim_count": len(used),
        "missing_section_bindings": missing_bindings, "binding_held_paragraphs": held_paragraphs,
        "other_learning_items_held": other_held,
        "review_only": True, "training_allowed": False, "local_retrieval_allowed": False,
        "redistribution_allowed": False, "canonical_write": False}
    return descriptor, result


def registered_claim_chain(raw, path, revision, registry_raw):
    """Resolve only source-local claim references in the pinned chapter registry.

    The registry's verified status is its own editorial assertion, not
    independent verification or permission to reuse external material.
    """
    parts=PurePosixPath(path).parts
    if (len(parts)!=5 or parts[:2]!=("data","fagverk")
            or parts[-1]=="claims.json" or not parts[-1].endswith(".json")
            or not re.fullmatch(r"[0-9a-f]{40}",revision)):
        raise ValueError("Expected a chapter-local Fagverk module")
    registry_path=str(PurePosixPath(path).parent/"claims.json")
    doc=json.loads(registry_raw)
    if (doc.get("schema")!="history_go_fagverk_claim_registry_v1"
            or doc.get("chapter_id")!=parts[-2] or doc.get("subject_id")!=parts[-3]
            or not isinstance(doc.get("sources"),list) or not isinstance(doc.get("claims"),list)):
        raise ValueError("Registry chapter or schema mismatch")
    sources={}
    for source in doc["sources"]:
        sid=clean(source["id"])
        if sid in sources:
            raise ValueError("Duplicate registry source ID")
        url=clean(source["url"])
        parsed=urlparse(url)
        if (parsed.scheme!="https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or any(c.isspace() for c in url)):
            raise ValueError("Invalid registered source URL")
        sources[sid]={"source_id":sid,"url":url,
                      **{k:clean(source[k]) for k in ("label","publisher","type","source_location")}}
    claims={}
    for claim in doc["claims"]:
        cid=clean(claim["id"])
        if cid in claims:
            raise ValueError("Duplicate registry claim ID")
        claims[cid]=claim
    result={}
    for key,record in candidates(json.loads(raw),"fagverk").items():
        ids=record["source_hints"]
        if not ids:
            continue
        if len(set(ids))!=len(ids):
            raise ValueError("Duplicate paragraph claim reference")
        section=key.rsplit(":p",1)[0]
        entries=[]
        for cid in sorted(ids):
            claim=claims.get(cid)
            if (not claim or claim.get("status")!="verified"
                    or not isinstance(claim.get("used_in"),list) or section not in claim["used_in"]):
                raise ValueError("Absent, unverified or unrelated registered claim: "+cid)
            refs=claim.get("source_ids")
            if (not isinstance(refs,list) or not refs or len(set(refs))!=len(refs)
                    or any(sid not in sources for sid in refs)):
                raise ValueError("Incomplete registered claim citations")
            entries.append({"claim_id":cid,"sources":[sources[sid] for sid in sorted(refs)]})
        result[key]=entries
    descriptor={"path":registry_path,"revision":revision,
                "sha256":hashlib.sha256(registry_raw).hexdigest(),
                "chapter_id":doc["chapter_id"]}
    return descriptor,result


def pending_registry_chain(raw, path, revision, registry_raw, source_registry_raw=None):
    """Inventory actual legacy registries for editorial review only.

    Neither older Psychology's chapter claims nor History's subject-wide
    registry asserts the verified+used_in contract required for approved
    chapter citations. Preserve their metadata without manufacturing either.
    """
    parts=PurePosixPath(path).parts
    if (len(parts)!=5 or parts[:2]!=("data","fagverk")
            or parts[-1]=="claims.json" or not parts[-1].endswith(".json")
            or not re.fullmatch(r"[0-9a-f]{40}",revision)):
        raise ValueError("Expected pinned Fagverk module")
    doc=json.loads(raw); reg=json.loads(registry_raw)
    historical=parts[2]=="historie"
    if historical:
        if (reg.get("registry_id")!="claims_historie_canonical_v1"
                or reg.get("schema_version")!="1.0" or reg.get("subject_id")!="historie"
                or reg.get("status")!="active_production" or source_registry_raw is None):
            raise ValueError("Expected the canonical History claim and source registries")
        source_reg=json.loads(source_registry_raw)
        if (source_reg.get("registry_id")!="sources_historie_canonical_v1"
                or source_reg.get("schema_version")!="1.0" or source_reg.get("subject_id")!="historie"
                or source_reg.get("status")!="active_production"):
            raise ValueError("History source registry mismatch")
        source_rows=source_reg["sources"]; ck="claim_id"; sk="source_id"
        registry_path="data/fag/historie/claims_historie_canonical_v1.json"
        module_sources={}
        for row in doc.get("sources",[]):
            sid=clean(row["id"])
            if sid in module_sources: raise ValueError("Duplicate module source")
            module_sources[sid]=clean(row["url"])
    else:
        if (parts[2]!="psykologi" or reg.get("schema")!="history_go_fagverk_chapter_claims_v1"
                or reg.get("chapter_id")!=parts[3] or reg.get("subject_id")!=parts[2]
                or doc.get("schema")!="history_go_fagverk_chapter_module_v1"
                or doc.get("chapter_id")!=parts[3] or doc.get("subject_id")!=parts[2]
                or source_registry_raw is not None):
            raise ValueError("Psychology chapter registry mismatch")
        source_rows=reg["sources"]; ck="id"; sk="id"
        registry_path=str(PurePosixPath(path).parent/"claims.json")
    sources={}
    internal_sources={}
    for row in source_rows:
        sid=clean(row[sk])
        if sid in sources: raise ValueError("Duplicate pending source ID")
        url=clean(row["url"])
        u=urlparse(url)
        # Internal place references are not general factual evidence. Keep a
        # pinned locator separately until the actual place is checked.
        if (not historical and row.get("type")=="internal_place_record"
                and url.startswith("data/places/") and url.endswith(".json")
                and all(x not in ("",".","..") for x in url.split("/"))
                and "\\" not in url and not any(c.isspace() for c in url)):
            internal_sources[sid]=url
            sources[sid]=None;continue
        # Never turn an unsafe or unresolvable legacy URL into evidence.
        if u.scheme!="https" or not u.hostname or u.username is not None or u.password is not None or any(c.isspace() for c in url):
            sources[sid]=None;continue
        entry={"source_id":sid,"url":url,"publisher":clean(row["publisher"]),
               "label":clean(row["title"] if historical else row["label"]),
               "type":clean(row["source_type"] if historical else row["type"])}
        if not historical:
            entry["source_location"]=clean(row["source_location"])
        sources[sid]=entry
    claims={}
    for row in reg["claims"]:
        cid=clean(row[ck])
        if cid in claims: raise ValueError("Duplicate pending claim ID")
        claims[cid]=row
    chains={}
    for key,record in candidates(doc,"fagverk").items():
        ids=record["source_hints"]
        if len(set(ids))!=len(ids): raise ValueError("Duplicate paragraph claim reference")
        entries=[]
        for cid in sorted(ids):
            if cid not in claims: raise ValueError("Absent pending claim ID: "+cid)
            refs=claims[cid]["source_ids"]
            if not isinstance(refs,list) or not refs or len(set(refs))!=len(refs) or any(sid not in sources for sid in refs):
                raise ValueError("Unresolved pending source IDs: "+cid)
            issues=[]; evidence=[]
            for sid in sorted(refs):
                ref=sources[sid]
                if ref is None:
                    issues.append({"source_id":sid,
                        **({"reason":"internal_place_reference_requires_review","repository_path":internal_sources[sid]}
                           if sid in internal_sources else {"reason":"unsafe_or_unusable_url"})})
                    continue
                if historical and module_sources.get(sid)!=ref["url"]:
                    issues.append({"source_id":sid,"reason":"module_source_missing_or_mismatch"})
                evidence.append(ref)
            entries.append({"claim_id":cid,"sources":evidence,"issues":issues,
                            "status":"pending_factual_and_rights_review"})
        chains[key]=entries
    desc={"path":registry_path,"revision":revision,
          "sha256":hashlib.sha256(registry_raw).hexdigest(),
          "subject_id":parts[2],"chapter_id":parts[3],"scope":"pending_only"}
    if historical:
        desc["source_registry"]={"path":"data/fag/historie/sources_historie_canonical_v1.json",
                                 "sha256":hashlib.sha256(source_registry_raw).hexdigest()}
    return desc,chains


def export(raw, review, registry_raw=None, *, local_retrieval=False, source_registry_raw=None):
    parsed=json.loads(raw)
    if ("naeringsliv_work_review" in review or is_naeringsliv_work_path(review.get("path"))
            or is_naeringsliv_work_document(parsed)):
        raise ValueError("Næringsliv claims-v1 chapter is pending review; no corpus or retrieval")
    if is_film_source_path(review.get("path")) or is_film_module_document(parsed):
        raise ValueError("Film Fagverket review is pending; no corpus or retrieval")
    if is_health_source_path(review.get("path")) or (isinstance(parsed,dict) and parsed.get("schema")==HEALTH_MODULE_SCHEMA):
        raise ValueError("Health education inventory is not an approved corpus")
    if is_literature_module_path(review.get("path")) or (isinstance(parsed,dict) and parsed.get("schema")==LITERATURE_MODULE_SCHEMA):
        raise ValueError("Literature foundation module inventory is not an approved corpus")
    if isinstance(parsed,dict) and parsed.get("schema")==STRICT_BIOLOGY_SCHEMA:
        raise ValueError("Strict Biology inventory is not an approved corpus")
    if isinstance(parsed,dict) and parsed.get("schema")==PHILOSOPHY_ARTICLE_SCHEMA:
        raise ValueError("Philosophy article inventory is not an approved corpus")
    if isinstance(parsed,dict) and parsed.get("schema")==RELIGION_ARTICLE_SCHEMA:
        raise ValueError("Religion article inventory is not an approved corpus")
    if is_psychology_article_path(review.get("path")) or (isinstance(parsed,dict) and parsed.get("schema")==PSYCHOLOGY_ARTICLE_SCHEMA):
        raise ValueError("Psychology article inventory is not an approved corpus")
    pending="pending_claim_registry" in review or any("pending_claim_sources" in item for item in review["records"].values())
    if pending and not local_retrieval:
        raise ValueError("Pending legacy claim registry is review-only")
    if hashlib.sha256(raw).hexdigest() != review["sha256"]:
        raise ValueError("Source digest does not match reviewed bytes")
    layout = review["layout"]
    prefixes = {"place": "data/places/", "fagverk": "data/fagverk/"}
    if layout not in prefixes:
        raise ValueError("Unsupported layout")
    path, revision = review["path"], review["revision"]
    if (not re.fullmatch(r"[0-9a-f]{40}", revision)
            or not path.startswith(prefixes[layout]) or not path.endswith(".json")
            or any(p in ("", ".", "..") for p in path.split("/"))):
        raise ValueError("Expected pinned revision and supported source path")
    url = ("https://github.com/Paradispartiet/History-Go/blob/"
           + revision + "/" + quote(path, safe="/"))
    available = candidates(parsed, layout)
    registry,chains=None,{}
    pending_desc,pending_chains=None,{}
    if pending:
        if layout!="fagverk" or registry_raw is None or "claim_registry" in review:
            raise ValueError("Pinned pending registry required for local review")
        pending_desc,pending_chains=pending_registry_chain(raw,path,revision,registry_raw,source_registry_raw)
        if pending_desc!=review.get("pending_claim_registry"):
            raise ValueError("Pending registry descriptor mismatch")
    elif source_registry_raw is not None:
        raise ValueError("Unexpected legacy source registry")
    elif registry_raw is not None or "claim_registry" in review:
        if layout!="fagverk" or registry_raw is None or "claim_registry" not in review:
            raise ValueError("Pinned registry bytes and review descriptor required")
        registry,chains=registered_claim_chain(raw,path,revision,registry_raw)
        if registry!=review["claim_registry"]:
            raise ValueError("Claim registry revision or digest mismatch")
    selected = review["records"]
    if not isinstance(selected, dict) or not selected:
        raise ValueError("Explicit reviewed record selection required")
    rows = []
    for key, decision in sorted(selected.items()):
        if key not in available:
            raise ValueError(f"Unknown reviewed record: {key}")
        if local_retrieval:
            if (layout!="fagverk" or decision.get("public_content") is not True
                    or any(decision.get(f) is not v for f,v in LOCAL_RETRIEVAL_AUTH.items())
                    or "candidate_trace" not in decision
                    or (available[key]["trace_type"]!="concept_definition" and registry is None and pending_desc is None)):
                raise ValueError(f"Local factual and rights review incomplete: {key}")
            actual=available[key]
            trace={"type":actual["trace_type"],"source_claim_ids":actual["source_hints"],
                   "text_sha256":hashlib.sha256(actual["text"].encode()).hexdigest()}
            if decision["candidate_trace"]!=trace:
                raise ValueError("Local reviewed candidate trace mismatch: "+key)
            if pending_desc is not None:
                reviewed=pending_chains.get(key,[])
                if decision.get("pending_claim_sources")!=reviewed:
                    raise ValueError("Pending local citation review mismatch: "+key)
                if reviewed and (decision.get("legacy_claim_sources_reviewed") is not True
                        or any(c["issues"] or not c["sources"] for c in reviewed)):
                    raise ValueError("Legacy source issues or explicit per-record citation review required: "+key)
        elif (any(decision.get(f) is not True for f in ("training_approved","redistribution_approved","public_content"))
                or decision.get("local_retrieval_approved") is True):
            raise ValueError(f"Rights or privacy review incomplete: {key}")
        facts = decision["canonical_fact_ids"]
        if not isinstance(facts, list) or not facts:
            raise ValueError("Reviewed canonical fact IDs required")
        record = available[key]
        stable_id = hashlib.sha256((path + "#" + key).encode()).hexdigest()
        row = {"id": f"history-go:{layout}:{stable_id}",
               "kind": "place" if layout == "place" else "subject",
               "language": "nb", "title": record["title"],
               "group_id": clean(decision["group_id"]),
               "canonical_fact_ids": facts,
               "approved": True, "public_content": True,
               "source": {"url": url, "revision": revision,
                          "rights": clean(decision["rights"]),
                          "reviewer": clean(decision["reviewer"])},
               "content": {"text": record["text"]},
               "origin": {"record_key": key, "claim_ids": record["source_hints"],
                          "trace_type": record["trace_type"]}}
        if registry is not None:
            expected=chains.get(key,[])
            if decision.get("registered_claim_sources")!=expected:
                raise ValueError("Registered claim review mismatch: "+key)
            if expected:
                row["origin"].update(claim_registry=registry,registered_claim_sources=expected)
        elif "registered_claim_sources" in decision:
            raise ValueError("Registered claims without pinned registry")
        if local_retrieval:
            row.update(use_scope=LOCAL_RETRIEVAL_SCOPE,authorization=dict(LOCAL_RETRIEVAL_AUTH))
            if pending_desc is not None and pending_chains.get(key):
                row["origin"]["local_reviewed_legacy_claims"]={
                    "registry":pending_desc,"claims":[{"claim_id":c["claim_id"],"sources":c["sources"]} for c in pending_chains[key]],
                    "status":"local_editor_review_not_verified_registry"}
        normalize(row,local_retrieval=local_retrieval)
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--claim-registry", type=Path)
    args = parser.parse_args()
    rows = export(args.input.read_bytes(), json.loads(args.review.read_text(encoding="utf-8")),
                  args.claim_registry.read_bytes() if args.claim_registry else None)
    with args.out.open("x", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Exported {len(rows)} reviewed records")


if __name__ == "__main__":
    main()
