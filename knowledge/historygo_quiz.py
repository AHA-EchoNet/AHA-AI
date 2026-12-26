"""Convert explicitly reviewed History Go quiz records into AHA Knowledge JSONL."""
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlsplit
from collections import Counter, defaultdict

from knowledge import clean, normalize


def candidates(doc, layout):
    if layout not in ("sets", "cards"):
        raise ValueError("Unsupported quiz layout")
    result = {}
    for section in doc[layout]:
        parent = clean(section["set_id" if layout == "sets" else "card_id"])
        # Older canonical quiz sets have a stable set_id but no display title.
        # Use that exact source identifier as the review label; it is not a
        # new fact, Knowledge-ID, or synthesized title. Cards still require
        # their explicit title, and an explicitly empty title is invalid.
        title = parent if layout == "sets" and "title" not in section else clean(section["title"])
        for question in section["questions"]:
            key = clean(question["id"] if layout == "sets" else
                        f'{parent}:{question["number"]}')
            if key in result:
                raise ValueError(f"Duplicate question key: {key}")
            options = question["options"]
            index = question["answerIndex"]
            answer = clean(question["answer"])
            if (not isinstance(options, list) or len(options) < 2
                    or any(not isinstance(v, str) for v in options)
                    or type(index) is not int or not 0 <= index < len(options)
                    or clean(options[index]) != answer):
                raise ValueError(f"Inconsistent answer index: {key}")
            result[key] = {
                "title": title,
                "question": clean(question["question"]),
                "answer": answer,
                "explanation": clean(question["knowledge"]),
                "knowledge_unit": clean(question["primary_knowledge_unit_id"]),
                "source_question_id": question.get("sourceQuestionId", question.get("id")),
            }
    return result


def _locked_file(root, relative, entries):
    """Read only explicitly pinned bytes under the provided snapshot directory."""
    if not isinstance(relative, str) or "\\" in relative or relative.startswith("/") or any(
            part in ("", ".", "..") for part in relative.split("/")):
        raise ValueError("Invalid canonical Knowledge snapshot path")
    meta = entries.get(relative)
    if not isinstance(meta, dict) or set(meta) != {"sha256", "git_blob_sha"}:
        raise ValueError("Missing exact canonical Knowledge file lock: " + relative)
    root = Path(root).resolve()
    f = (root / PurePosixPath(relative)).resolve()
    if root not in f.parents:
        raise ValueError("Canonical Knowledge snapshot escapes root")
    raw = f.read_bytes()
    _verify_locked_bytes(raw, meta)
    return json.loads(raw)


def _verify_locked_bytes(raw, meta):
    if (not isinstance(meta, dict) or set(meta) != {"sha256", "git_blob_sha"}
            or not re.fullmatch(r"[0-9a-f]{64}", str(meta["sha256"]))
            or not re.fullmatch(r"[0-9a-f]{40}", str(meta["git_blob_sha"]))):
        raise ValueError("Invalid exact-byte snapshot lock")
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    if hashlib.sha256(raw).hexdigest() != meta["sha256"] or blob != meta["git_blob_sha"]:
        raise ValueError("Canonical Knowledge snapshot bytes do not match lock")


def load_canonical_snapshot(root, lock_raw, revision):
    """Resolve all manifest-declared registries, not just the global index.

    This is integrity verification against an explicit caller-pinned local
    snapshot, not proof of independent factual review or publishing rights.
    """
    lock = json.loads(lock_raw)
    if (not isinstance(lock, dict) or set(lock) != {"format", "repository", "revision", "registry_files", "quiz_files"}
            or lock["format"] != "aha-historygo-knowledge-snapshot-v1"
            or lock["repository"] != "Paradispartiet/History-Go"
            or lock["revision"] != revision or not re.fullmatch(r"[0-9a-f]{40}", revision)
            or not isinstance(lock["registry_files"], dict) or not isinstance(lock["quiz_files"], dict)):
        raise ValueError("Canonical Knowledge snapshot revision or format mismatch")
    entries = lock["registry_files"]
    manifest = _locked_file(root, "knowledge_manifest.json", entries)
    if manifest.get("schema") != "history_go_knowledge_manifest_v1":
        raise ValueError("Unsupported canonical Knowledge manifest")
    configs = manifest.get("runtime", {}).get("subjectCanonicalRegistries")
    if not isinstance(configs, dict):
        raise ValueError("Missing canonical subject registry manifest")
    paths = {"knowledge_manifest.json", "knowledge_units.generated.json"}
    scoped_ids = set()
    full_subjects = set()
    index = {}
    for subject, config in configs.items():
        if not isinstance(subject, str) or not re.fullmatch(r"[a-z_]+", subject) or not isinstance(config, dict):
            raise ValueError("Invalid canonical subject registry declaration")
        rel = config.get("knowledge_units")
        expected = f"subjects/{subject}/knowledge_units.generated.json"
        if rel != expected or rel in paths:
            raise ValueError("Unexpected or duplicate subject registry path")
        paths.add(rel)
        unit_ids = config.get("knowledge_unit_ids")
        if unit_ids is None:
            full_subjects.add(subject)
        elif (not isinstance(unit_ids, list) or not unit_ids or any(not isinstance(i, str) or not i for i in unit_ids)
              or len(set(unit_ids)) != len(unit_ids)):
            raise ValueError("Invalid scoped canonical Knowledge IDs")
        else:
            if scoped_ids.intersection(unit_ids):
                raise ValueError("Overlapping scoped canonical Knowledge IDs")
            scoped_ids.update(unit_ids)
        doc = _locked_file(root, rel, entries)
        rows = doc.get("units")
        if (doc.get("schema") != "history_go_knowledge_unit_registry_v1" or doc.get("subject_id") != subject
                or not isinstance(rows, list) or any(not isinstance(u, dict) or u.get("subject_id") != subject for u in rows)):
            raise ValueError("Canonical subject registry schema or ownership mismatch")
        if unit_ids is not None and sorted(u.get("knowledge_unit_id") for u in rows) != sorted(unit_ids):
            raise ValueError("Scoped canonical Knowledge registry coverage mismatch")
        _add_units(index, rows, rel)
    if set(entries) != paths:
        raise ValueError("Canonical Knowledge snapshot lock inventory differs from manifest")
    global_doc = _locked_file(root, "knowledge_units.generated.json", entries)
    rows = global_doc.get("units")
    if (global_doc.get("schema") != "history_go_knowledge_unit_registry_v1" or not isinstance(rows, list)
            or any(not isinstance(u, dict) or u.get("subject_id") in full_subjects
                   or u.get("knowledge_unit_id") in scoped_ids for u in rows)):
        raise ValueError("Global canonical Knowledge registry overlaps supplemental ownership")
    _add_units(index, rows, "knowledge_units.generated.json")
    reverse = defaultdict(set)
    for uid, (unit, _) in index.items():
        for qid in unit.get("quiz_refs", []):
            reverse[qid].add(uid)
    return {"revision": revision, "lock_sha256": hashlib.sha256(lock_raw).hexdigest(),
            "registry_count": len(paths) - 1, "unit_count": len(index),
            "index": index, "reverse": reverse, "quiz_files": lock["quiz_files"]}


def _add_units(index, rows, registry_path):
    for unit in rows:
        uid = unit.get("knowledge_unit_id")
        refs = unit.get("quiz_refs", [])
        if (not isinstance(uid, str) or not uid.startswith("ku_") or uid in index
                or not isinstance(refs, list) or any(not isinstance(q, str) or not q for q in refs)):
            raise ValueError("Invalid or duplicate canonical Knowledge unit")
        index[uid] = (unit, registry_path)


# The technology pathways use this literal editorial instruction as the
# Knowledge field. It names an anchor and framework but asserts no fact.
# Match the complete known template, not arbitrary instructional wording.
_INSTRUCTION_ONLY_KNOWLEDGE = re.compile(
    r"riktig svar må begrunnes med .+, det konkrete ankeret .+ og minst én eksplisitt begrepsrelasjon\.?",
    re.IGNORECASE)


def instruction_only_knowledge(value):
    return isinstance(value, str) and bool(
        _INSTRUCTION_ONLY_KNOWLEDGE.fullmatch(" ".join(value.split())))


# Editorial scope is separate from source identity and factual truth. A
# game-facing learning prompt or story attribution can be useful in History
# Go without being a freestanding academic fact. We preserve the original
# records and require editorial clarification before exporting such quiz
# material to a general language/knowledge corpus.
_PRODUCT_CONTEXT = re.compile(r"\bhistory\s?go\b|\b(?:placecard|storycard|next_scene|story_id|quiz_id|badge_id|knowledge_unit_id|target_id)\b|\b(?:produksjonsregelen|generatorregel|quizzen skal|storyens tags|manifestet bruker)\b", re.I)
_PLAYER_CONTEXT = re.compile(r"\bspilleren\s+(?:kan|skal|må|får)\s+(?:observere|forstå|møte|lese|lete|samle|ikke eksponeres)\b|\b(?:lar|ber)\s+spilleren\s+(?:lese|lete|spørre)\b|\bdet spilleren kan observere\b", re.I)
_STORY_ATTRIBUTION = re.compile(r"\bstory(?:en(?:s)?|-data(?:en)?)\b", re.I)
_QUIZ_EDITORIAL = re.compile(r"\b(?:denne quizen|quizspørsmålet|spørsmålet tester|spørsmålet treffer storyens|trygg quizdata|trygg naturquiz)\b", re.I)
_SOURCE_PENDING = re.compile(r"\b(?:må kildebelegges|trenger kilde|kilde mangler|skal fylles ut|placeholder|tbd)\b", re.I)


def _source_reference_is_story(value):
    return isinstance(value, str) and value.startswith("data/stories/") and value.endswith(".json")


def _source_reference_is_producer_rule(value):
    return isinstance(value, str) and (value.startswith("data/quiz/regler/") or value == "manual_production_notes")


def editorial_context_flags(value, *, story_reference=False):
    """Explicit delivery/editorial markers; not a truth or rights classifier."""
    if not isinstance(value, str):
        return []
    text = " ".join(value.split())
    flags = []
    if _PRODUCT_CONTEXT.search(text):
        flags.append("product_or_authoring_context")
    if _PLAYER_CONTEXT.search(text):
        flags.append("player_observation_or_delivery_context")
    if story_reference and _STORY_ATTRIBUTION.search(text):
        flags.append("local_story_attribution_requires_factual_rewrite")
    if _QUIZ_EDITORIAL.search(text):
        flags.append("quiz_editorial_context")
    if _SOURCE_PENDING.search(text):
        flags.append("explicit_unresolved_editorial_note")
    return flags


# A correct quiz answer can be a name, a number, or a date without
# carrying the question's subject and relation. This is valid for game
# delivery, but not a freestanding academic Knowledge proposition.
_FRAGMENT_QUESTION = re.compile(r"^(?:hvem|når|hvor mange|hvor mye|hvilket år|hvilken dato|(?:i )?hvilken (?:bygning|institusjon|person)|hva er museet fysisk avgrenset til)\b",re.I)
def _normalized_answer_fragment(value):
    if not isinstance(value,str): return ""
    return " ".join(unicodedata.normalize("NFC",value).split()).rstrip(" .")

def answer_fragment_requires_context(unit, question):
    """Conservative review-only screen; not automatic paraphrase or dedup.

    Compare the exact answer to the existing atomic claim. A fragment is
    not a false answer and its original quiz and fact IDs remain untouched.
    """
    claim=_normalized_answer_fragment(unit.get("canonical_claim"))
    answer=_normalized_answer_fragment(question.get("answer"))
    prompt=question.get("question","")
    if not claim or claim.casefold()!=answer.casefold() or not isinstance(prompt,str) or not _FRAGMENT_QUESTION.match(prompt.strip()):
        return False
    if re.fullmatch(r"[^\W_]+(?:[-’'][^\W_]+)*",claim,re.UNICODE): return True
    if re.fullmatch(r"[0-9]{1,4}\.? (?:januar|februar|mars|april|mai|juni|juli|august|september|oktober|november|desember)(?: [0-9]{1,4})?",claim,re.I):
        return True
    if re.fullmatch(r"[0-9]+(?:[ ,.]?[0-9]+)*(?: (?:kr|kroner|meter|km|år|personer|lag|dager))?",claim,re.I):
        return True
    parts=claim.split()
    if 2<=len(parts)<=7 and parts[0][0].isupper() and all(
        (p[0].isupper() and p.replace("-","").replace("’","").isalpha())
        or p in {"de","da","van","von","av","der","den","og","hus","gate","plass","park","villa","museum"} for p in parts):
        return True
    return False


def _canonical_editorial_flags(unit):
    sources = unit.get("sources", [])
    # A malformed sources value must not silently gain factual approval.
    refs = [s for s in sources if isinstance(s, dict)] if isinstance(sources, list) else []
    flags = editorial_context_flags(unit.get("canonical_claim"), story_reference=any(
        _source_reference_is_story(s.get("title")) for s in refs))
    if any(s.get("claim_basis") == "generator_rule" or _source_reference_is_producer_rule(s.get("title")) for s in refs):
        flags.append("generator_rule_not_factual_evidence")
    return sorted(set(flags))


def quiz_editorial_scope(doc, layout):
    """Classify explicit question/explanation context from original bytes.

    This preserves quiz identity and produces review-only reasons. A real
    film-analysis use of 'storyen' and a sports rule involving a player
    do not count by themselves.
    """
    if layout not in ("sets", "cards"):
        raise ValueError("Unsupported quiz layout")
    out = {}
    for section in doc[layout]:
        parent = clean(section["set_id" if layout == "sets" else "card_id"])
        for q in section["questions"]:
            key = clean(q["id"] if layout == "sets" else f'{parent}:{q["number"]}')
            values = q.get("source", [])
            if isinstance(values, str):
                values = [values]
            if not isinstance(values, list):
                values = []
            values = list(values)
            aliases = doc.get("sources", {})
            if isinstance(aliases, dict):
                values += [aliases.get(v) for v in values if isinstance(v, str) and isinstance(aliases.get(v), str)]
            story = any(_source_reference_is_story(v) for v in values)
            flags = editorial_context_flags(q.get("knowledge"), story_reference=story)
            flags += editorial_context_flags(q.get("question"), story_reference=story)
            if answer_fragment_requires_context({"canonical_claim":q.get("knowledge")},q):
                flags.append("quiz_answer_fragment_requires_question_context")
            if q.get("claim_basis") == "generator_rule" or any(_source_reference_is_producer_rule(v) for v in values):
                flags.append("generator_rule_not_factual_evidence")
            if flags:
                out[key] = sorted(set(flags))
    return out


def _exact_public_url(value):
    # Keep the original URL bytes: query strings and fragments can identify
    # different documents or locators. Do not follow redirects or infer rights.
    if not isinstance(value,str) or not value or len(value)>2048 or any(c.isspace() or ord(c)<32 for c in value):
        return None
    try:
        p=urlsplit(value)
        if p.scheme not in ("http","https") or not p.hostname or p.username or p.password:
            return None
        _=p.port
    except ValueError:
        return None
    return value


def _source_binding_digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def _structured_quiz_source_resolution(declared,doc,found,path,revision):
    """Validate structured question references against local and canonical IDs.

    The three references must carry the same explicit URL. This proves only
    metadata consistency in a pinned snapshot, not retrieval or fact support.
    A source's question-specific locator is preserved as metadata, not proof.
    """
    bindings=[];unresolved=[]
    local=doc.get("sources")
    if (not isinstance(local,list) or any(not isinstance(row,dict)
            or not isinstance(row.get("id"),str) or not row["id"] for row in local)):
        return {"status":"pending","bindings":[],"unresolved":[{"reason":"malformed_structured_local_source_inventory"}],
                "factual_review_approved":False,"training_approved":False}
    inventory=defaultdict(list)
    for row in local:
        inventory[row["id"]].append(row)
    counts=Counter(row.get("source_id") for row in declared
                   if isinstance(row.get("source_id"),str) and row["source_id"])
    for row in declared:
        sid=row.get("source_id")
        if not isinstance(sid,str) or not sid or counts[sid]!=1:
            unresolved.append({"reason":"invalid_or_duplicate_structured_question_source_id"})
            continue
        base={"label":sid,"upstream_source_id":sid}
        url=_exact_public_url(row.get("url"))
        if url is None:
            unresolved.append({**base,"reason":"missing_or_invalid_structured_question_url"})
            continue
        entries=inventory.get(sid,[])
        if len(entries)!=1 or _exact_public_url(entries[0].get("url"))!=url:
            unresolved.append({**base,"reason":"missing_duplicate_or_conflicting_structured_local_source"})
            continue
        matched=[]
        for uid,(unit,_) in found.items():
            refs=unit.get("sources",[])
            for ref in refs if isinstance(refs,list) else []:
                if isinstance(ref,dict) and ref.get("source_id")==sid:
                    matched.append((uid,ref))
        if not matched:
            unresolved.append({**base,"reason":"no_explicit_matching_structured_canonical_source_id"})
            continue
        if (len({uid for uid,_ in matched})!=len(matched)
                or any(_exact_public_url(ref.get("url"))!=url for _,ref in matched)):
            unresolved.append({**base,"reason":"duplicate_or_conflicting_structured_canonical_source"})
            continue
        locator=row.get("locator")
        if locator is not None and not isinstance(locator,str):
            unresolved.append({**base,"reason":"invalid_structured_question_source_locator"})
            continue
        for uid,ref in matched:
            binding={"revision":revision,"quiz_path":path,"source_label":sid,"exact_url":url}
            bindings.append({**base,**binding,"knowledge_unit_id":uid,
                             "scoped_binding_sha256":_source_binding_digest(binding),
                             "exact_url_sha256":hashlib.sha256(url.encode()).hexdigest(),
                             "structured_source_id":sid,
                             **({"question_source_locator":locator} if locator is not None else {})})
    return {"status":"pending" if unresolved or not bindings else "resolved_for_review",
            "bindings":bindings,"unresolved":unresolved,"upstream_source_id_is_global_identity":False,
            "source_retrieved":False,"factual_review_approved":False,"independence_verified":False,
            "training_approved":False}


def quiz_source_resolution(q,doc,found,path,revision):
    """Resolve only explicit local source labels in the exact locked quiz.

    Generator source_id values can be repeated across unrelated local source
    maps. Preserve them as upstream labels, never as global document identity.
    Exact URL equality is only a review hint, not proof of independence,
    rights, source retrieval, claim support or canonical approval.
    """
    declared=q.get("source",[])
    if isinstance(declared,str):
        declared=[declared]
    if isinstance(declared,list) and declared and all(isinstance(row,dict) for row in declared):
        return _structured_quiz_source_resolution(declared,doc,found,path,revision)
    if not isinstance(declared,list) or any(not isinstance(a,str) or not a for a in declared):
        return {"status":"pending","bindings":[],"unresolved":[{"reason":"malformed_quiz_source_inventory"}],
                "factual_review_approved":False,"training_approved":False}
    if not declared:
        return None
    local=doc.get("sources",{})
    bindings=[];unresolved=[]
    for label in sorted(set(declared)):
        mapped=local.get(label) if isinstance(local,dict) and label in local else None
        direct=_exact_public_url(label)
        url=_exact_public_url(mapped) if mapped is not None else direct
        if mapped is not None and (url is None or (direct is not None and direct!=url)):
            unresolved.append({"label":label,"reason":"invalid_or_conflicting_local_source_mapping"})
            continue
        matched=[]
        for uid,(unit,_) in found.items():
            for ref in unit.get("sources",[]) if isinstance(unit.get("sources"),list) else []:
                if not isinstance(ref,dict): continue
                explicit=_exact_public_url(ref.get("url"))
                if ref.get("title")!=label and not (url and explicit==url):
                    continue
                matched.append((uid,ref,explicit))
        if not matched:
            unresolved.append({"label":label,"reason":"no_explicit_matching_canonical_source_reference"})
            continue
        for uid,ref,explicit in matched:
            sid=ref.get("source_id")
            base={"label":label,"knowledge_unit_id":uid,"upstream_source_id":sid if isinstance(sid,str) else None}
            if ("url" in ref and explicit is None) or (url and explicit and url!=explicit):
                unresolved.append({**base,"reason":"invalid_or_conflicting_canonical_source_url"})
                continue
            resolved=url or explicit or _exact_public_url(ref.get("title"))
            if not resolved:
                unresolved.append({**base,"reason":"source_alias_has_no_explicit_url"})
                continue
            binding={"revision":revision,"quiz_path":path,"source_label":label,"exact_url":resolved}
            bindings.append({**base,**binding,"scoped_binding_sha256":_source_binding_digest(binding),
                             "exact_url_sha256":hashlib.sha256(resolved.encode()).hexdigest()})
    return {"status":"pending" if unresolved or not bindings else "resolved_for_review",
            "bindings":bindings,"unresolved":unresolved,"upstream_source_id_is_global_identity":False,
            "source_retrieved":False,"factual_review_approved":False,"independence_verified":False,
            "training_approved":False}


def canonical_review_preflight(raw, path, revision, snapshot):
    """Metadata only; flags describe identity integrity, never factual or training approval."""
    if snapshot["revision"] != revision or path not in snapshot["quiz_files"]:
        raise ValueError("Quiz file not present in same pinned canonical Knowledge snapshot")
    _verify_locked_bytes(raw, snapshot["quiz_files"][path])
    doc = json.loads(raw)
    pending = candidates(doc, "sets")  # existing answer and source record checks
    delivery_flags = quiz_editorial_scope(doc, "sets")
    questions = [q for section in doc["sets"] for q in section["questions"]]
    frequencies = Counter(q.get("quiz_id") for q in questions if isinstance(q.get("quiz_id"), str))
    out = {}
    for q in questions:
        key = clean(q["id"])
        if key not in pending:
            raise ValueError("Quiz candidate identity mismatch")
        quiz_id = q.get("quiz_id")
        ids = q.get("knowledge_unit_ids")
        primary = q.get("primary_knowledge_unit_id")
        reasons = []
        if not isinstance(quiz_id, str) or not quiz_id or frequencies[quiz_id] != 1:
            reasons.append("quiz_id_missing_or_not_unique")
        if (not isinstance(ids, list) or not ids or any(not isinstance(i, str) or not i for i in ids)
                or len(set(ids)) != len(ids) or primary not in ids):
            reasons.append("primary_or_unit_id_list_invalid")
            ids = []
        missing = [uid for uid in ids if uid not in snapshot["index"]]
        if missing:
            reasons.append("canonical_units_missing")
        found = {uid: snapshot["index"][uid] for uid in ids if uid in snapshot["index"]}
        if any(u.get("status") != "reviewed" for u, _ in found.values()):
            reasons.append("canonical_unit_not_reviewed_upstream")
        if any(u.get("subject_id") != q.get("categoryId") for u, _ in found.values()):
            reasons.append("canonical_unit_subject_mismatch")
        if isinstance(quiz_id, str) and set(ids) != snapshot["reverse"].get(quiz_id, set()):
            reasons.append("canonical_reverse_quiz_reference_mismatch")
        if instruction_only_knowledge(pending[key]["explanation"]):
            reasons.append("instruction_only_knowledge")
        if any(instruction_only_knowledge(u.get("canonical_claim")) for u, _ in found.values()):
            reasons.append("canonical_claim_is_instruction")
        unit_flags = {uid: flags for uid, (u, _) in found.items() if (flags := _canonical_editorial_flags(u))}
        if key in delivery_flags:
            reasons.append("quiz_delivery_context_requires_editorial_review")
        if unit_flags:
            reasons.append("canonical_claim_delivery_context_requires_editorial_review")
        fragments=[uid for uid,(u,_) in found.items() if answer_fragment_requires_context(u,q)]
        if fragments:
            reasons.append("canonical_answer_fragment_requires_question_context")
        source_review=quiz_source_resolution(q,doc,found,path,revision)
        out[key] = {"quiz_id": quiz_id, "primary_knowledge_unit_id": primary,
                    "source_knowledge_unit_ids": ids,
                    "resolved_units": [{"knowledge_unit_id": uid, "registry_path": reg, "upstream_status": u.get("status")}
                                       for uid, (u, reg) in found.items()],
                    "missing_unit_ids": missing, "identity_status": "hold" if reasons else "ready_for_factual_review",
                    "hold_reasons": reasons,
                    **({"source_resolution_review":source_review} if source_review is not None else {}),
                    **({"answer_fragment_review":{"unit_ids":fragments,"academic_import_approved":False}}
                       if fragments else {}),
                    **({"editorial_scope_review": {"question_flags": delivery_flags.get(key, []),
                        "unit_flags": unit_flags, "academic_import_approved": False}}
                       if key in delivery_flags or unit_flags else {})}
    return {"format": "aha-historygo-quiz-canonical-preflight-v1", "revision": revision,
            "lock_sha256": snapshot["lock_sha256"], "registry_count": snapshot["registry_count"],
            "unit_count": snapshot["unit_count"], "questions": out,
            "training_approved": False, "redistribution_approved": False}


def export(raw, review):
    # Preflight data requires a later explicit reviewed revalidation workflow.
    # It is never an authorization to train, even if someone edits flags.
    if "canonical_quiz_preflight" in review or any("canonical_identity" in d for d in review.get("questions", {}).values()):
        raise ValueError("Canonical quiz preflight is pending review, not an approved corpus")
    if hashlib.sha256(raw).hexdigest() != review["sha256"]:
        raise ValueError("Source file digest differs from reviewed bytes")
    revision = review["revision"]
    path = review["path"]
    layout = review["layout"]
    prefix = "data/quiz/" if layout == "sets" else "data/quizcards/"
    if (not re.fullmatch(r"[0-9a-f]{40}", revision)
            or not path.startswith(prefix) or not path.endswith(".json")
            or any(s in ("", ".", "..") for s in path.split("/"))):
        raise ValueError("Source must have a pinned revision and allowed quiz path")
    source_url = ("https://github.com/Paradispartiet/History-Go/blob/"
                  + revision + "/" + quote(path, safe="/"))
    doc = json.loads(raw)
    questions = candidates(doc, layout)
    delivery_flags = quiz_editorial_scope(doc, layout)
    selected = review["questions"]
    if not isinstance(selected, dict) or not selected:
        raise ValueError("Select explicitly reviewed questions")
    rows = []
    for key, decision in sorted(selected.items()):
        if key not in questions:
            raise ValueError(f"Unknown reviewed question: {key}")
        if any(decision.get(flag) is not True for flag in (
                "training_approved", "redistribution_approved", "public_content")):
            raise ValueError(f"Rights or privacy review incomplete: {key}")
        facts = decision["canonical_fact_ids"]
        if not isinstance(facts, list) or not facts:
            raise ValueError(f"Reviewed fact IDs required: {key}")
        q = questions[key]
        if instruction_only_knowledge(q["explanation"]):
            raise ValueError(f"Instruction-only Knowledge is not a factual explanation: {key}")
        # Recompute from pinned source, never trust edited review flags.
        if key in delivery_flags:
            raise ValueError(f"Quiz delivery/editorial context requires factual rewrite: {key}")
        stable_id = hashlib.sha256((path + "#" + key).encode()).hexdigest()
        row = {
            "id": "history-go:quiz:" + stable_id,
            "kind": "quiz",
            "language": "nb",
            "title": q["title"],
            "group_id": clean(decision["group_id"]),
            "canonical_fact_ids": facts,
            "approved": True,
            "public_content": True,
            "source": {"url": source_url, "revision": revision,
                       "rights": clean(decision["rights"]),
                       "reviewer": clean(decision["reviewer"])},
            "content": {k: q[k] for k in ("question", "answer", "explanation")},
            "origin": {"question_key": key, "knowledge_unit": q["knowledge_unit"],
                       "source_question_id": q["source_question_id"]},
        }
        normalize(row)
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rows = export(args.input.read_bytes(), json.loads(args.review.read_text(encoding="utf-8")))
    with args.out.open("x", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Exported {len(rows)} reviewed questions")


if __name__ == "__main__":
    main()
