"""Prepare metadata-only source review queues, and run explicit approved imports."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import aha_language
import aha_idiom
import aha_writing
import historygo_text
import historygo_quiz
from freeze_corpus import freeze, freeze_local_retrieval
from knowledge import LOCAL_RETRIEVAL_AUTH

ADAPTERS = {
    "language": ("EchoNetAHA/AHA-EchoNet", aha_language.export, "entries", None),
    "idiom": ("EchoNetAHA/AHA-EchoNet", aha_idiom.export, "entries", None),
    "writing": ("Paradispartiet/Skrivekunstakademiet", aha_writing.export, "passages", None),
    "place": ("Paradispartiet/History-Go", historygo_text.export, "records", "place"),
    "fagverk": ("Paradispartiet/History-Go", historygo_text.export, "records", "fagverk"),
    "quiz_sets": ("Paradispartiet/History-Go", historygo_quiz.export, "questions", "sets"),
    "quiz_cards": ("Paradispartiet/History-Go", historygo_quiz.export, "questions", "cards"),
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def source_identity(kind, repo, revision, path):
    if kind not in ADAPTERS or repo != ADAPTERS[kind][0]:
        raise ValueError("Unsupported source or repository")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Pin a full commit SHA")
    if any(p in ("", ".", "..") for p in path.split("/")) or "\\" in path:
        raise ValueError("Invalid source path")
    if kind=="language":
        valid=path==aha_language.PATH
    elif kind=="idiom":
        valid=path==aha_idiom.PATH
    elif kind=="writing":
        valid=aha_writing.source_path(path)
    else:
        prefix={"place":"data/places/","fagverk":"data/fagverk/",
                "quiz_sets":"data/quiz/","quiz_cards":"data/quizcards/"}[kind]
        valid=(path.startswith(prefix) and path.endswith(".json")) or (kind=="fagverk" and historygo_text.is_literature_module_path(path))
    if not valid:
        raise ValueError("Invalid adapter source path")


def pending():
    return {"training_approved":False,"redistribution_approved":False,
            "public_content":False,"rights":"","reviewer":"",
            "group_id":"","canonical_fact_ids":[]}


def annotate_canonical_claim_candidates(records, descriptor, claims, canonical_snapshot, revision):
    """Use the existing locked Knowledge index, only for exact identity candidates.

    This records possible pre-existing identities, not semantic equivalence,
    a source approval, or a new Knowledge ID.
    """
    if canonical_snapshot.get("revision") != revision:
        raise ValueError("Canonical snapshot revision mismatch")
    import unicodedata
    def exact(value): return unicodedata.normalize("NFC", str(value).strip())
    existing={}
    for uid,(unit,registry_path) in canonical_snapshot["index"].items():
        existing.setdefault(exact(unit["canonical_claim"]),[]).append({
            "knowledge_unit_id":uid,"subject_id":unit["subject_id"],
            "registry_path":registry_path,"upstream_status":unit.get("status")})
    for cid,record in records.items():
        matches=existing.get(exact(claims[cid]),[])
        record["canonical_identity_preflight"]={
            "status":"exact_existing_claim_candidates" if matches else "no_exact_existing_claim",
            "existing_matches":sorted(matches,key=lambda x:x["knowledge_unit_id"]),
            "canonical_id_allocated":False,"approved":False}
    descriptor["canonical_snapshot"]={"revision":revision,"lock_sha256":canonical_snapshot["lock_sha256"],
        "registry_count":canonical_snapshot["registry_count"],"unit_count":canonical_snapshot["unit_count"]}


def prepare(raw,kind,repo,revision,path,registry_raw=None,source_registry_raw=None,*,canonical_snapshot=None,registry_path=None,chapter_descriptor_raw=None,academic_index_raw=None,psychology_claim_ledgers=None):
    source_identity(kind,repo,revision,path)
    _,_,field,layout=ADAPTERS[kind]
    entries={}
    excluded=0
    registry=None
    candidate_registry=None
    canonical_preflight=None
    if canonical_snapshot is not None and kind not in ("quiz_sets","fagverk"):
        raise ValueError("Canonical Knowledge preflight applies only to quiz sets or supported Fagverk reviews")
    if source_registry_raw is not None and (registry_raw is None or kind!="fagverk"):
        raise ValueError("Source registry requires a Fagverk claim registry")
    if registry_raw is not None and kind!="fagverk":
        raise ValueError("Claim registry applies only to Fagverk")
    if registry_path is not None and kind!="fagverk":
        raise ValueError("Explicit area ledger path applies only to religion articles")
    if kind=="fagverk" and historygo_text.is_psychology_article_path(path):
        if any(x is not None for x in (registry_raw,source_registry_raw,registry_path,chapter_descriptor_raw,academic_index_raw)):
            raise ValueError("Psychology article requires only its six pinned claim ledgers and optional canonical snapshot")
        descriptor,records=historygo_text.psychology_article_pending(raw,path,revision,psychology_claim_ledgers)
        if canonical_snapshot is not None:
            claims={row["id"]:row["claim"] for ledger in psychology_claim_ledgers.values()
                    for row in json.loads(ledger)["claims"]}
            annotate_canonical_claim_candidates(records,descriptor,claims,canonical_snapshot,revision)
        return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                "path":path,"sha256":sha(raw),"layout":layout,"psychology_article_review":descriptor,
                "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                "excluded_candidates":descriptor["analytical_cases_held"]+len(descriptor["unbound_fields_held"])}
    if psychology_claim_ledgers is not None:
        raise ValueError("Six psychology ledgers apply only to psychology articles")
    if kind=="fagverk" and historygo_text.is_naeringsliv_work_path(path):
        if source_registry_raw is not None or registry_path is not None or canonical_snapshot is not None or psychology_claim_ledgers is not None:
            raise ValueError("Næringsliv claims-v1 uses the pinned chapter ledger and Fagverket index")
        descriptor,records=historygo_text.naeringsliv_work_pending(raw,path,revision,registry_raw,chapter_descriptor_raw,academic_index_raw)
        return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                "path":path,"sha256":sha(raw),"layout":layout,"naeringsliv_work_review":descriptor,
                "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                "excluded_candidates":descriptor["other_learning_items_held"]}
    if kind=="fagverk" and historygo_text.is_naeringsliv_work_document(json.loads(raw)):
        raise ValueError("Næringsliv claims-v1 requires genuine chapter path and pinned source review")
    if kind=="fagverk" and historygo_text.is_film_source_path(path):
        if source_registry_raw is not None or registry_path is not None or canonical_snapshot is not None:
            raise ValueError("Film review requires the existing chapter ledger and Fagverket index")
        descriptor,records=historygo_text.film_module_pending(raw,path,revision,registry_raw,chapter_descriptor_raw,academic_index_raw)
        return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                "path":path,"sha256":sha(raw),"layout":layout,"film_module_review":descriptor,
                "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                "excluded_candidates":descriptor["other_learning_items_held"]}
    if kind=="fagverk" and historygo_text.is_health_source_path(path):
        if registry_path is not None or canonical_snapshot is not None or academic_index_raw is not None:
            raise ValueError("Health requires pinned chapter, ledger and safety contract")
        descriptor,records=historygo_text.health_module_pending(raw,path,revision,registry_raw,source_registry_raw,chapter_descriptor_raw)
        return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                "path":path,"sha256":sha(raw),"layout":layout,"health_module_review":descriptor,
                "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                "excluded_candidates":0}
    if kind=="fagverk" and historygo_text.is_literature_module_path(path):
        if source_registry_raw is not None or registry_path is not None or canonical_snapshot is not None:
            raise ValueError("Literature module review requires its own canonical chapter and index")
        descriptor,records=historygo_text.literature_module_pending(raw,path,revision,registry_raw,chapter_descriptor_raw,academic_index_raw)
        return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                "path":path,"sha256":sha(raw),"layout":layout,"literature_module_review":descriptor,
                "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                "excluded_candidates":descriptor["worked_examples_and_misconceptions_held"]}
    # Older Philosophy calls did not supply the chapter summary. Accept an
    # explicit pinned descriptor for the existing article-identity review,
    # without allowing any other adapter to attach unrelated metadata.
    phi_descriptor = (kind=="fagverk" and chapter_descriptor_raw is not None
                      and re.fullmatch(r"data/fagverk/filosofi/articles/em_filosofi_[a-z0-9_]+\.json",path)
                      and json.loads(raw).get("schema")==historygo_text.PHILOSOPHY_ARTICLE_SCHEMA)
    if academic_index_raw is not None or (chapter_descriptor_raw is not None and not phi_descriptor):
        raise ValueError("Chapter descriptor and academic index do not match supported source review")
    if kind=="writing":
        lines=raw.decode("utf-8").splitlines()
        # Suggest nonoverlapping heading-delimited ranges, not approved text.
        starts=[i for i,line in enumerate(lines) if re.match(r"^#{1,6} ",line)]
        if lines and (not starts or starts[0]!=0):
            starts.insert(0,0)
        for start,end in zip(starts,starts[1:]+[len(lines)]):
            if not any(line.strip() for line in lines[start:end]):
                continue
            excerpt="\n".join(lines[start:end])
            entries[f"lines-{start+1}-{end}"]={**pending(),"title":"",
                "start_line":start+1,"end_line":end,"passage_sha256":sha(excerpt.encode("utf-8"))}
    else:
        doc=json.loads(raw)
        if kind=="fagverk" and historygo_text.is_film_module_document(doc):
            raise ValueError("Film module path and pinned source review required")
        if kind=="fagverk" and doc.get("schema")==historygo_text.HEALTH_MODULE_SCHEMA:
            raise ValueError("Health module path and pinned safety review required")
        if kind=="fagverk" and doc.get("schema")==historygo_text.STRICT_BIOLOGY_SCHEMA:
            if registry_raw is None or source_registry_raw is not None or registry_path is not None:
                raise ValueError("Strict Biology review requires exactly its pinned subject source registry")
            descriptor,records=historygo_text.strict_biology_pending(raw,path,revision,registry_raw)
            if canonical_snapshot is not None:
                claims={row["id"]:row["claim"] for row in doc["verifiedClaims"]}
                annotate_canonical_claim_candidates(records,descriptor,claims,canonical_snapshot,revision)
            return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                    "path":path,"sha256":sha(raw),"layout":layout,
                    "strict_biology_review":descriptor,
                    "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                    "excluded_candidates":descriptor["questions_held"]+descriptor["cases_held"]}
        if kind=="fagverk" and doc.get("schema")==historygo_text.PHILOSOPHY_ARTICLE_SCHEMA:
            if canonical_snapshot is not None or registry_path is not None:
                raise ValueError("Philosophy requires its pinned article index and source registry")
            descriptor,records=historygo_text.philosophy_article_pending(raw,path,revision,registry_raw,source_registry_raw,chapter_descriptor_raw)
            return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                    "path":path,"sha256":sha(raw),"layout":layout,"philosophy_article_review":descriptor,
                    "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                    "excluded_candidates":descriptor["paragraphs_held_without_explicit_claim_binding"]+1}
        if kind=="fagverk" and doc.get("schema")==historygo_text.PSYCHOLOGY_ARTICLE_SCHEMA:
            raise ValueError("Psychology article requires its canonical path and pinned ledgers")
        if kind=="fagverk" and doc.get("schema")==historygo_text.RELIGION_ARTICLE_SCHEMA:
            if canonical_snapshot is not None:
                raise ValueError("Religion canonical identity requires separate review")
            descriptor,records=historygo_text.religion_article_pending(raw,path,revision,registry_raw,source_registry_raw,registry_path)
            return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,"revision":revision,
                    "path":path,"sha256":sha(raw),"layout":layout,
                    "religion_article_review":descriptor,
                    "records":{key:{**pending(),**record} for key,record in sorted(records.items())},
                    "excluded_candidates":descriptor["analytical_cases_held"]}
        if registry_path is not None:
            raise ValueError("Explicit area ledger path applies only to religion articles")
        if canonical_snapshot is not None and kind=="fagverk":
            raise ValueError("Canonical snapshot supported only for strict Biology and psychology article Fagverk")
        if kind=="language":
            if doc["schema_version"]!=1 or not isinstance(doc["entries"],list):
                raise ValueError("Unsupported dictionary schema")
            seen=set()
            for row in doc["entries"]:
                key=row["id"]
                if not re.fullmatch(r"sp-\d{5}",key) or key in seen:
                    raise ValueError("Invalid dictionary ID")
                seen.add(key)
                if row["status"]=="kildekontrollert" and aha_language.verified_sources(row):
                    entries[key]=pending()
                else:
                    excluded+=1
        elif kind=="idiom":
            for key,row in aha_idiom.candidates(doc).items():
                if aha_idiom.meaning_sources(row):
                    entries[key]={**pending(),"meaning_reviewed":False,
                                  "editorial_status":row["status"]}
                else:
                    excluded+=1
        else:
            candidates=(historygo_text.candidates(doc,layout) if kind in ("place","fagverk")
                        else historygo_quiz.candidates(doc,layout))
            entries={key:pending() for key in sorted(candidates)}
            if kind in ("quiz_sets","quiz_cards"):
                for key, flags in historygo_quiz.quiz_editorial_scope(doc, layout).items():
                    entries[key]["editorial_scope_review"]={"question_flags":flags,"academic_import_approved":False}
            if canonical_snapshot is not None:
                canonical_preflight=historygo_quiz.canonical_review_preflight(raw,path,revision,canonical_snapshot)
                for key, identity in canonical_preflight.pop("questions").items():
                    entries[key]["canonical_identity"]=identity
            if kind=="fagverk":
                # Review metadata distinguishes a glossary definition from a
                # paragraph with claim references. The IDs are source-local
                # hints, not newly approved canonical facts or source truth.
                for key, record in candidates.items():
                    entries[key]["candidate_trace"]={
                        "type":record["trace_type"],
                        "source_claim_ids":record["source_hints"],
                        "text_sha256":sha(record["text"].encode("utf-8"))}
                if registry_raw is not None:
                    reg=json.loads(registry_raw)
                    if reg.get("schema")=="history_go_fagverk_claim_registry_v1":
                        if source_registry_raw is not None: raise ValueError("Unexpected source registry")
                        registry,chains=historygo_text.registered_claim_chain(raw,path,revision,registry_raw)
                        for key, decision in entries.items():
                            decision["registered_claim_sources"]=chains.get(key,[])
                    else:
                        candidate_registry,chains=historygo_text.pending_registry_chain(raw,path,revision,registry_raw,source_registry_raw)
                        for key, decision in entries.items():
                            decision["pending_claim_sources"]=chains.get(key,[])
                # Analytical passages are explicitly excluded from the factual queue.
                excluded=sum(s.get("paragraphTraceTypes",[]).count("analytical") for s in doc["sections"])
    return {"format":"aha-pending-review-v1","adapter":kind,"repository":repo,
            "revision":revision,"path":path,"sha256":sha(raw),
            **({"layout":layout} if layout else {}),
            **({"claim_registry":registry} if registry is not None else {}),
            **({"pending_claim_registry":candidate_registry} if candidate_registry is not None else {}),
            **({"canonical_quiz_preflight":canonical_preflight} if canonical_preflight is not None else {}),
            field:entries,"excluded_candidates":excluded}


def approved_export(raw,review,registry_raw=None):
    kind=review["adapter"]
    source_identity(kind,review["repository"],review["revision"],review["path"])
    if review["format"]!="aha-pending-review-v1" or sha(raw)!=review["sha256"]:
        raise ValueError("Review source mismatch")
    _,export,field,layout=ADAPTERS[kind]
    if kind=="fagverk" and ("naeringsliv_work_review" in review or historygo_text.is_naeringsliv_work_path(review.get("path"))
                            or historygo_text.is_naeringsliv_work_document(json.loads(raw))):
        raise ValueError("Næringsliv claims-v1 chapter is pending review; no approved corpus")
    if kind=="fagverk" and ("film_module_review" in review or historygo_text.is_film_source_path(review.get("path"))
                            or historygo_text.is_film_module_document(json.loads(raw))):
        raise ValueError("Film Fagverket review is pending; no corpus import")
    if "literature_module_review" in review or historygo_text.is_literature_module_path(review.get("path")) or (kind=="fagverk" and json.loads(raw).get("schema")==historygo_text.LITERATURE_MODULE_SCHEMA):
        raise ValueError("Literature module review is pending; no corpus import")
    if ("health_module_review" in review or historygo_text.is_health_source_path(review.get("path"))
            or (kind=="fagverk" and json.loads(raw).get("schema")==historygo_text.HEALTH_MODULE_SCHEMA)):
        raise ValueError("Health education review is pending; no corpus import")
    if "philosophy_article_review" in review or (kind=="fagverk" and json.loads(raw).get("schema")==historygo_text.PHILOSOPHY_ARTICLE_SCHEMA):
        raise ValueError("Philosophy article review is pending; no corpus import")
    if "psychology_article_review" in review or (kind=="fagverk" and (historygo_text.is_psychology_article_path(review.get("path")) or json.loads(raw).get("schema")==historygo_text.PSYCHOLOGY_ARTICLE_SCHEMA)):
        raise ValueError("Psychology article review is pending; no corpus import")
    if "religion_article_review" in review or (kind=="fagverk" and json.loads(raw).get("schema")==historygo_text.RELIGION_ARTICLE_SCHEMA):
        raise ValueError("Religion article review is pending; no corpus import")
    if "strict_biology_review" in review or (kind=="fagverk" and json.loads(raw).get("schema")==historygo_text.STRICT_BIOLOGY_SCHEMA):
        raise ValueError("Strict Biology review is pending; no corpus import")
    if "canonical_quiz_preflight" in review or any("canonical_identity" in item for item in review[field].values()):
        raise ValueError("Canonical quiz preflight is pending review, not an approved corpus")
    if "pending_claim_registry" in review or any("pending_claim_sources" in item for item in review[field].values()):
        raise ValueError("Pending legacy claim registry is review-only, not an approved corpus")
    if registry_raw is not None and kind!="fagverk":
        raise ValueError("Claim registry applies only to Fagverk")
    if layout and review.get("layout")!=layout:
        raise ValueError("Review layout mismatch")
    selected={}
    for key,decision in review[field].items():
        flags=[decision.get(k) for k in ("training_approved","redistribution_approved","public_content")]
        if flags==[False,False,False]:
            continue
        if any(flag is not True for flag in flags):
            raise ValueError("Partial approval: "+key)
        selected[key]=decision
    if not selected:
        raise ValueError("No explicitly approved records")
    if kind=="fagverk":
        expected=prepare(raw,kind,review["repository"],review["revision"],review["path"],registry_raw)[field]
        for key, decision in selected.items():
            # Older pending queues did not include this metadata. A supplied
            # trace, however, must exactly match the pinned source bytes.
            if "candidate_trace" in decision and (
                    key not in expected or decision["candidate_trace"]!=expected[key]["candidate_trace"]):
                raise ValueError("Fagverk candidate trace mismatch: "+key)
    if kind=="fagverk":
        return export(raw,{**review,field:selected},registry_raw)
    return export(raw,{**review,field:selected})


def batch_import(jobs,out):
    """Only local snapshots and review files, no automatic downloads or publication."""
    if not isinstance(jobs,list) or not jobs:
        raise ValueError("Provide source/review pairs")
    out=Path(out)
    if out.exists():
        raise FileExistsError(out)
    rows=[]
    seen=set()
    for job in jobs:
        if len(job) not in (2,3):
            raise ValueError("Expected source/review and optional registry")
        source,review_path=job[:2]
        registry_raw=Path(job[2]).read_bytes() if len(job)==3 else None
        review=json.loads(Path(review_path).read_text(encoding="utf-8"))
        identity=(review["repository"],review["revision"],review["path"],review["adapter"])
        if identity in seen:
            raise ValueError("Duplicate source review")
        seen.add(identity)
        rows.extend(approved_export(Path(source).read_bytes(),review,registry_raw))
    # Freeze checks canonical fact grouping and split separation across ALL adapters.
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        payload=Path(temp)/"reviewed.jsonl"
        payload.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
        return freeze([payload],out,demo=False)


def batch_local_retrieval(jobs,out):
    """Use explicit local-only factual/rights decisions, never train/export."""
    if not isinstance(jobs,list) or not jobs or Path(out).exists():
        raise ValueError("Expected explicit review jobs and a new output directory")
    seen=set(); rows=[]
    for job in jobs:
        if len(job) not in (2,3,4): raise ValueError("Expected Fagverk source and review")
        raw=Path(job[0]).read_bytes()
        review=json.loads(Path(job[1]).read_text(encoding="utf-8"))
        reg=Path(job[2]).read_bytes() if len(job)>=3 else None
        source_reg=Path(job[3]).read_bytes() if len(job)==4 else None
        source_identity("fagverk",review["repository"],review["revision"],review["path"])
        identity=(review["repository"],review["revision"],review["path"])
        if identity in seen: raise ValueError("Duplicate local source")
        seen.add(identity)
        if (review.get("format")!="aha-pending-review-v1" or review.get("adapter")!="fagverk"
                or review.get("layout")!="fagverk" or review.get("sha256")!=sha(raw)):
            raise ValueError("Unsupported local retrieval review")
        if ("naeringsliv_work_review" in review or historygo_text.is_naeringsliv_work_path(review.get("path"))
                or historygo_text.is_naeringsliv_work_document(json.loads(raw))):
            raise ValueError("Næringsliv claims-v1 chapter pending review cannot activate local retrieval")
        if ("film_module_review" in review or historygo_text.is_film_source_path(review.get("path"))
                or historygo_text.is_film_module_document(json.loads(raw))):
            raise ValueError("Film Fagverket pending review cannot activate local retrieval")
        if "literature_module_review" in review or historygo_text.is_literature_module_path(review.get("path")) or json.loads(raw).get("schema")==historygo_text.LITERATURE_MODULE_SCHEMA:
            raise ValueError("Literature module pending review cannot activate local retrieval")
        if ("health_module_review" in review or historygo_text.is_health_source_path(review.get("path"))
                or json.loads(raw).get("schema")==historygo_text.HEALTH_MODULE_SCHEMA):
            raise ValueError("Health education pending review cannot activate local retrieval")
        if "philosophy_article_review" in review or json.loads(raw).get("schema")==historygo_text.PHILOSOPHY_ARTICLE_SCHEMA:
            raise ValueError("Philosophy article pending review cannot activate local retrieval")
        if "psychology_article_review" in review or historygo_text.is_psychology_article_path(review.get("path")) or json.loads(raw).get("schema")==historygo_text.PSYCHOLOGY_ARTICLE_SCHEMA:
            raise ValueError("Psychology article pending review cannot activate local retrieval")
        if "religion_article_review" in review or json.loads(raw).get("schema")==historygo_text.RELIGION_ARTICLE_SCHEMA:
            raise ValueError("Religion article pending review cannot activate local retrieval")
        if "strict_biology_review" in review or json.loads(raw).get("schema")==historygo_text.STRICT_BIOLOGY_SCHEMA:
            raise ValueError("Strict Biology pending review cannot activate local retrieval")
        expected=prepare(raw,"fagverk",review["repository"],review["revision"],review["path"],reg,source_reg)
        if (review.get("claim_registry")!=expected.get("claim_registry")
                or review.get("pending_claim_registry")!=expected.get("pending_claim_registry")):
            raise ValueError("Local registry descriptor mismatch")
        selected={}
        for key,decision in review["records"].items():
            if decision.get("local_retrieval_approved") is not True:
                continue
            if any(decision.get(k) is not v for k,v in LOCAL_RETRIEVAL_AUTH.items()):
                raise ValueError("Conflicting or incomplete local-only rights: "+key)
            original=expected["records"].get(key)
            if not original or decision.get("candidate_trace")!=original.get("candidate_trace"):
                raise ValueError("Local record identity mismatch: "+key)
            if (decision.get("registered_claim_sources")!=original.get("registered_claim_sources")
                    or decision.get("pending_claim_sources")!=original.get("pending_claim_sources")):
                raise ValueError("Local citation review mismatch: "+key)
            selected[key]=decision
        if not selected:raise ValueError("No explicitly local-reviewed record in source")
        rows.extend(historygo_text.export(raw,{**review,"records":selected},reg,local_retrieval=True,source_registry_raw=source_reg))
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        payload=Path(temp)/"local-retrieval.jsonl"
        payload.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
        return freeze_local_retrieval([payload],out)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("prepare")
    q.add_argument("source",type=Path)
    q.add_argument("--adapter",choices=tuple(ADAPTERS),required=True)
    q.add_argument("--repo",required=True)
    q.add_argument("--revision",required=True)
    q.add_argument("--path",required=True)
    q.add_argument("--out",type=Path,required=True)
    q.add_argument("--claim-registry",type=Path)
    q.add_argument("--claim-registry-path",help="Canonical repository path of the pinned religion area ledger")
    q.add_argument("--source-registry",type=Path)
    q.add_argument("--chapter-descriptor",type=Path,help="Pinned canonical chapter descriptor")
    q.add_argument("--academic-index",type=Path,help="Pinned Fagverket index for supported bounded chapter reviews")
    q.add_argument("--psychology-claim-ledger",nargs=2,action="append",default=[],metavar=("CHAPTER","FILE"),help="One entry per pinned psychology chapter ledger")
    q.add_argument("--canonical-snapshot",type=Path)
    q.add_argument("--canonical-lock",type=Path)
    b=sub.add_parser("import")
    b.add_argument("--pair",nargs=2,action="append",default=[],metavar=("SOURCE","REVIEW"))
    b.add_argument("--fagverk-pair",nargs=3,action="append",default=[],metavar=("SOURCE","REVIEW","REGISTRY"))
    b.add_argument("--out",type=Path,required=True)
    l=sub.add_parser("local-retrieval")
    l.add_argument("--pair",nargs=2,action="append",default=[],metavar=("SOURCE","REVIEW"))
    l.add_argument("--fagverk-pair",nargs=3,action="append",default=[],metavar=("SOURCE","REVIEW","REGISTRY"))
    l.add_argument("--historical-pair",nargs=4,action="append",default=[],metavar=("SOURCE","REVIEW","CLAIMS","SOURCES"))
    l.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.command=="prepare":
        if bool(args.canonical_snapshot)!=bool(args.canonical_lock):
            p.error("Canonical snapshot directory and lock are both required")
        if len({k for k,v in args.psychology_claim_ledger})!=len(args.psychology_claim_ledger):
            p.error("Duplicate psychology chapter ledger")
        canonical=historygo_quiz.load_canonical_snapshot(args.canonical_snapshot,args.canonical_lock.read_bytes(),args.revision) if args.canonical_snapshot else None
        review=prepare(args.source.read_bytes(),args.adapter,args.repo,args.revision,args.path,
                       args.claim_registry.read_bytes() if args.claim_registry else None,
                       args.source_registry.read_bytes() if args.source_registry else None,
                       canonical_snapshot=canonical,registry_path=args.claim_registry_path,
                       chapter_descriptor_raw=args.chapter_descriptor.read_bytes() if args.chapter_descriptor else None,
                       academic_index_raw=args.academic_index.read_bytes() if args.academic_index else None,
                       psychology_claim_ledgers={k:Path(v).read_bytes() for k,v in args.psychology_claim_ledger} if args.psychology_claim_ledger else None)
        with args.out.open("x",encoding="utf-8") as f:
            json.dump(review,f,ensure_ascii=False,indent=2)
            f.write("\n")
        print(json.dumps({"candidates":len(review[ADAPTERS[args.adapter][2]]),
                          "excluded":review["excluded_candidates"],"approved":0}))
    elif args.command=="local-retrieval":
        report=batch_local_retrieval(args.pair+args.fagverk_pair+args.historical_pair,args.out)
        print(json.dumps({"corpus_id":report["corpus_id"],"mode":report["mode"],"report":report["report"]},ensure_ascii=False,indent=2))
    else:
        report=batch_import(args.pair+args.fagverk_pair,args.out)
        print(json.dumps({"corpus_id":report["corpus_id"],"mode":report["mode"],
                          "splits":report["splits"]},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
