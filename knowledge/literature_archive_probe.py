"""Aggregate-only schema readiness probe for the public CC0 Bokselskap archive.

The existing literature intake adapter remains the sole parser and approval path.
No content, filenames, document identifiers or passage hashes appear in the report.
A successful probe is neither rights approval nor semantic quality verification.
"""
import argparse
import json
import sys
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


def report(raw):
    # Diagnose parser admission independently of passage extraction.
    schema=Counter()
    details = Counter()
    for _,data in xml_members(raw):
        try:
            _,removed,layout=parse_document(data)
            schema[layout+("_external_dtd_removed" if removed else "_no_dtd")]+=1
        except LiteratureSchemaError as exc:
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
