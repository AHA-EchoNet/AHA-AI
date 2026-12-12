"""Aggregate-only schema readiness probe for the public CC0 Bokselskap archive.

The existing literature intake adapter remains the sole parser and approval path.
No content, filenames, document identifiers or passage hashes appear in the report.
A successful probe is neither rights approval nor semantic quality verification.
"""
import argparse
import json
import sys
import re
from literature_intake import passages
import xml.etree.ElementTree as ET
from literature_intake import DECLARATION, EXTERNAL_DTD, TEI
from collections import Counter
from pathlib import Path
from literature_intake import archive_bytes, review_queue, ARCHIVE_URL, xml_members, parse_document, LiteratureSchemaError, digest

PINNED_SHA256="5bca77169226f9f2e9ca142cd10b7a8c39b922e43b3fd6739daba68eda00c7fb"

def rejection_detail(data, reason):
    """Classify only known rejections, using fixed labels for public logs."""
    if reason not in {"unsafe_or_unsupported_dtd", "unsupported_body_layout"}:
        return reason
    decoded = data.decode("utf-8-sig")
    if reason == "unsafe_or_unsupported_dtd":
        declarations = list(DECLARATION.finditer(decoded))
        if len(declarations) != 1:
            return "multiple_declarations"
        start = declarations[0].start()
        if EXTERNAL_DTD.match(decoded, start):
            return "unexpected_prologue"
        if "[" in decoded[start:decoded.find(">", start)]:
            return "internal_subset_marker"
        return "unsupported_declaration_form"

    # Only reached after parse_document accepted the prologue and parsed XML.
    xml = EXTERNAL_DTD.sub("", decoded, count=1)
    if DECLARATION.search(xml):
        return "unresolved_declaration"
    root = ET.fromstring(xml)
    ns = TEI if root.tag == TEI + "TEI" else ""
    if len(root.findall(f"./{ns}text/{ns}body")) > 1:
        return "multiple_direct_bodies"
    if root.find(f"./{ns}text/{ns}group") is not None:
        return "grouped_texts"
    if root.find(f".//{ns}body") is not None:
        return "nonstandard_body_path"
    if any(node.tag.split("}")[-1] == "body" for node in root.iter()):
        return "different_body_namespace"
    return "missing_body" if root.find(ns + "text") is not None else "missing_text"



def metadata(data):
    # Only called for documents already admitted by parse_document.
    xml = EXTERNAL_DTD.sub("", data.decode("utf-8-sig"), count=1)
    if DECLARATION.search(xml):
        raise ValueError("Unexpected declaration")
    root = ET.fromstring(xml)
    ns = TEI if root.tag == TEI + "TEI" else ""
    header = root.find(ns + "teiHeader")
    authors = set()
    languages = set()
    if header is not None:
        for node in header.findall(f"./{ns}fileDesc/{ns}titleStmt/{ns}author"):
            name = " ".join(" ".join(node.itertext()).casefold().split())
            if name:
                authors.add(name)
        for node in header.findall(f".//{ns}langUsage/{ns}language"):
            languages.add(node.get("ident", ""))
    for node in [root, *root.findall(ns + "text")]:
        languages.add(node.get("{http://www.w3.org/XML/1998/namespace}lang", ""))
    aliases = {"nb": "nb", "nob": "nb", "nn": "nn", "nno": "nn",
               "no": "no", "nor": "no", "da": "da", "dan": "da"}
    codes = {aliases.get(value.lower().split("-")[0], "other")
             for value in languages if value.strip()}
    language = "multiple" if len(codes) > 1 else next(iter(codes), "missing")
    availability = root.findall(f"./{ns}teiHeader/{ns}fileDesc/{ns}publicationStmt/{ns}availability")
    rights = "missing"
    if availability:
        rights = "licence" if any(a.find(".//" + ns + "licence") is not None for a in availability) else "availability_only"
    hints = set()
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        if tag in {"author", "byline", "docAuthor", "textLang", "licence", "availability"}:
            hints.add(tag)
        if node.get("lang") or node.get("{http://www.w3.org/XML/1998/namespace}lang"):
            hints.add("language_attribute")
    candidates = set()
    for node in root.findall(f"./{ns}text/{ns}front//{ns}docAuthor"):
        name = " ".join(" ".join(node.itertext()).casefold().split())
        if 2 <= len(name) <= 120 and any(c.isalpha() for c in name):
            candidates.add(name)
    if not candidates:
        status = "header_only" if authors else "missing"
    elif authors:
        status = "agreement" if authors == candidates else "conflict"
    else:
        status = "single_front" if len(candidates) == 1 else "multiple_front"
    return authors, language, rights, hints, status, candidates


# Exploratory orthographic signals, not verified language or publication dates.
MARKERS = {
    "bokmal": {"meg", "deg", "seg", "også", "nå", "hva", "etter", "ble", "selv"},
    "nynorsk": {"eg", "ikkje", "kva", "noko", "berre", "frå", "sjølv", "viss", "mykje"},
    "older": {"mig", "dig", "sig", "ogsaa", "nu", "hvad", "efter", "blev", "skulde"},
    "dialect": {"æ", "mæ", "dæ", "itte", "veitj", "dokker"},
}
VOCABULARY = set().union(*MARKERS.values())


def spelling_profile(counts):
    scores = Counter()
    for label, forms in MARKERS.items():
        if sum(counts[t] > 0 for t in forms) >= 3:
            scores[label] = sum(counts[t] for t in forms)
    if not scores or max(scores.values()) < 12:
        return "uncertain"
    label, hits = scores.most_common(1)[0]
    return label if hits * 3 >= sum(scores.values()) * 2 else "mixed"


def near_repeat(tokens, path, index):
    """Screen equal-length passages for one substitution across documents.

    One half must be unchanged. Compare with the first exemplar per half
    to bound memory and work. Counts are lower bounds.
    """
    if not 20 <= len(tokens) <= 150:
        return False
    mid = len(tokens) // 2
    found = False
    for side, half in enumerate((tokens[:mid], tokens[mid:])):
        key = (len(tokens), side, digest(" ".join(half).encode()))
        other, exemplar = index.setdefault(key, (path, tokens))
        if other != path and sum(a != b for a, b in zip(tokens, exemplar)) == 1:
            found = True
    return found


def quality_profile(raw, works):
    expected = {work["path"]: work for work in works}
    hints = Counter()
    signals = {}
    near_index = {}
    screened = near = 0
    rights_fields = Counter()
    language_words = Counter()
    author_words = Counter()
    candidate_status = Counter()
    candidate_names = set()
    author_coverage = Counter()
    unit_words = Counter()
    spelling = Counter()
    first_seen = {}
    owners = {}
    parent = {}
    normalized_repeats = cross_document = grouped = 0

    def component(path):
        while parent[path] != path:
            parent[path] = parent[parent[path]]
            path = parent[path]
        return path

    for path, data in xml_members(raw):
        if path not in expected:
            continue
        parent[path] = path
        authors, language, rights, fields, status, candidates = metadata(data)
        candidate_status[status] += 1
        candidate_names.update(candidates)
        hints.update(fields)
        rights_fields[rights] += 1
        for name in authors:
            parent[component(path)] = component(owners.setdefault(name, path))
        rows, _ = passages(data)
        work = expected.pop(path)
        if [row["sha256"] for row in rows] != [p["sha256"] for p in work["passages"]]:
            raise ValueError("Passage inventory mismatch")
        grouped += int("work_index" in rows[0])
        words = sum(row["word_count"] for row in rows)
        language_words[language] += words
        if len(authors) == 1:
            author_words[next(iter(authors))] += words
            author_coverage["single"] += 1
        else:
            author_coverage["multiple" if authors else "missing"] += 1
        for row in rows:
            unit_words[path, row.get("work_index", 1)] += row["word_count"]
            tokens = re.findall(r"\w+", row["text"].casefold())
            unit = path, row.get("work_index", 1)
            if unit not in signals:
                signals[unit] = Counter()
            signals[unit].update(t for t in tokens if t in VOCABULARY)
            if 20 <= len(tokens) <= 150:
                screened += 1
                near += near_repeat(tokens, path, near_index)
            spelling.update(t for t in tokens if t in {"ikke", "ikkje", "jeg", "eg", "mig", "meg", "ogsaa", "også"})
            if not tokens:
                continue
            key = digest(" ".join(tokens).encode())
            if key in first_seen:
                normalized_repeats += 1
                previous = first_seen[key]
                if previous != path and len(tokens) >= 20:
                    cross_document += 1
                    parent[component(path)] = component(previous)
            else:
                first_seen[key] = path
    if expected:
        raise ValueError("Incomplete quality profile")
    groups = Counter(component(path) for path in parent)
    profiles = Counter()
    profile_words = Counter()
    for unit, counts in signals.items():
        label = spelling_profile(counts)
        profiles[label] += 1
        profile_words[label] += unit_words[unit]
    return {"spelling_units": dict(profiles), "spelling_words": dict(profile_words),
            "metadata_hints_documents": dict(hints), "screened_passages": screened,
            "one_substitution_cross_document_hits": near,
            "rights_fields_documents": dict(rights_fields),
            "declared_language_words": dict(language_words),
            "front_author_review": dict(candidate_status),
            "distinct_front_labels": len(candidate_names),
            "author_fields_documents": dict(author_coverage),
            "distinct_author_labels": len(owners),
            "top_10_single_author_words": sum(n for _, n in author_words.most_common(10)),
            "grouped_documents": grouped, "text_units_with_passages": len(unit_words),
            "largest_unit_words": max(unit_words.values(), default=0),
            "spelling_counts": dict(spelling),
            "normalized_repeated_passages": normalized_repeats,
            "long_repeats_outside_first_document": cross_document,
            "provisional_split_groups": len(groups),
            "largest_split_group_documents": max(groups.values(), default=0)}

def report(raw):
    # Diagnose parser admission independently of passage extraction.
    schema=Counter()
    details = Counter()
    declarations = Counter()
    for _,data in xml_members(raw):
        try:
            _,removed,layout=parse_document(data)
            schema[layout+("_external_dtd_removed" if removed else "_no_dtd")]+=1
        except LiteratureSchemaError as exc:
            if exc.code == "unsafe_or_unsupported_dtd":
                for match in DECLARATION.finditer(data.decode("utf-8-sig")):
                    label = "entity" if match.group().upper().endswith("ENTITY") else "doctype"
                    declarations[label] += 1
            schema[exc.code]+=1
            details[rejection_detail(data, exc.code)] += 1
    queue=review_queue(raw)
    works=queue["works"]
    blocks=queue["blocked"]
    lengths=Counter()
    passage_hashes=set()
    repeated=0
    characters=0
    words=0
    total=0
    for work in works:
        for p in work["passages"]:
            n=p["characters"]
            characters+=n
            words+=p["word_count"]
            total+=1
            band="20-99" if n<100 else "100-399" if n<400 else "400-999" if n<1000 else "1000-11999" if n<12000 else "12000"
            lengths[band]+=1
            if p["sha256"] in passage_hashes:repeated+=1
            passage_hashes.add(p["sha256"])
    if total!=queue["candidate_passages"] or queue["training_approved"]!=0:
        raise ValueError("Unexpected intake state")
    return {"format":"aha-literature-public-probe-v1",
            "dataset":queue["dataset"],"version":queue["version"],
            "archive_url":ARCHIVE_URL,"archive_sha256":queue["archive_sha256"],
            "archive_bytes":queue["archive_bytes"],
            "eligible_xml_documents":len(works),"blocked_xml_documents":len(blocks),
            "blocked_by_reason":dict(sorted(Counter(b["reason"] for b in blocks).items())),
            "eligible_passages":total,"characters":characters,"word_count":words,
            "quality":quality_profile(raw, works),
            "blocked_declaration_markers":dict(declarations),
            "rejection_details":dict(sorted(details.items())),
            "schema_diagnostics":dict(sorted(schema.items())),
            "xml_documents":sum(schema.values()),
            "excluded_passages_in_eligible_documents":sum(w["excluded_passages"] for w in works),
            "passage_length_bands":dict(sorted(lengths.items())),
            "exact_repeated_passages":repeated,"distinct_passage_hashes":len(passage_hashes),
            "status":"ready_for_local_review" if total else "no_eligible_passages",
            "source_text_exported":False,"source_identifiers_exported":False,
            "training_approved":0,"training_started":False,"independent_quality_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--allow-public-cc0-inspection",action="store_true")
    a=p.parse_args()
    if not a.allow_public_cc0_inspection:p.error("Explicit public inspection opt-in required")
    try:
        raw=archive_bytes(a.archive)
        if digest(raw)!=PINNED_SHA256:raise ValueError("Pinned archive digest mismatch")
        r=report(raw)
    except Exception as exc:
        # No tracebacks or exception messages: malformed input might include text.
        print("AHA_PUBLIC_LITERATURE_PROBE_FAILED "+json.dumps({"error_class":type(exc).__name__,"training_started":False,"source_text_exported":False}),file=sys.stderr)
        return 1
    print("AHA_PUBLIC_LITERATURE_PROBE "+json.dumps(r,sort_keys=True))
    return 0 if r["eligible_passages"] else 1

if __name__=="__main__":
    sys.exit(main())
