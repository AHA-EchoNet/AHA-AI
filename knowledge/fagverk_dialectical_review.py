"""Prepare source-bound analytical study cases, not factual training records.

The factual adapter remains unchanged. Analytical passages are retained in a
separate private worksheet for reviewing scope, competing explanations and
revision conditions. A source reference is not proof of a claim.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

from historygo_text import candidates, plain
from private_review_stage import read_blob
from source_review import source_identity
from literature_intake import write_private

FORMAT = "aha-fagverk-dialectical-review-v1"
DIMENSIONS = ("source_fidelity", "alternative_explanations", "scope_conditions",
              "preserves_valid_prior", "productive_question", "uncertainty")
SIGNALS = {
    "alternative": r"alternativ(?:e)? (?:tolkning|forklaring)",
    "revision": r"svekkes|revideres",
    "limitations": r"rekkeviddegrense|kildebegrensning",
    "question": r"\?",
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode())


def build_cases(raw, source):
    if set(source) != {"adapter", "repository", "revision", "path", "git_blob"}:
        raise ValueError("Invalid source descriptor")
    if source["adapter"] != "fagverk":
        raise ValueError("Fagverket source required")
    source_identity("fagverk", source["repository"], source["revision"], source["path"])
    from private_review_stage import blob_id
    if blob_id(raw) != source["git_blob"]:
        raise ValueError("Source blob mismatch")
    doc = json.loads(raw)
    factual = candidates(doc, "fagverk")
    cases = []
    for section in doc["sections"]:
        traces = section.get("paragraphTraceTypes")
        if traces is None:
            continue
        sid = section["id"]
        analysis = []
        evidence = []
        for i, (paragraph, trace) in enumerate(zip(section["paragraphs"], traces), 1):
            key = f"{sid}:p{i}"
            if trace == "analytical":
                # Preserve exact bytes of the paragraph string; no splitting or paraphrase.
                plain(paragraph)
                analysis.append(dict(key=key, text=paragraph, sha256=digest(paragraph.encode()),
                    signals=[k for k, pat in SIGNALS.items() if re.search(pat, paragraph, re.I)]))
            elif trace == "claim_supported":
                row = factual[key]
                evidence.append(dict(key=key, text=paragraph, sha256=digest(paragraph.encode()),
                                     claim_ids=row["source_hints"]))
        if not analysis:
            continue
        case = dict(source=source, source_sha256=digest(raw), section_id=sid,
                    analytical_passages=analysis, factual_evidence_candidates=evidence,
                    status="pending_review", requires_external_claim_verification=True)
        case["id"] = fingerprint(case)
        cases.append(case)
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Repeated case")
    return cases


def prepare(sources):
    cases = []
    seen = set()
    for raw, source in sources:
        identity = (source["repository"], source["path"])
        if identity in seen:
            raise ValueError("Repeated source path")
        seen.add(identity)
        cases.extend(build_cases(raw, source))
    return dict(format=FORMAT, cases=cases, training_approved=0,
                factual_accuracy_verified=False, canonical_write=False)


def summary(packet):
    cases = packet["cases"]
    signals = Counter(s for c in cases for a in c["analytical_passages"] for s in a["signals"])
    return dict(cases=len(cases), sources=len({c["source"]["path"] for c in cases}),
                analytical_passages=sum(len(c["analytical_passages"]) for c in cases),
                factual_evidence_candidates=sum(len(c["factual_evidence_candidates"]) for c in cases),
                cases_with_evidence=sum(bool(c["factual_evidence_candidates"]) for c in cases),
                signal_counts=dict(sorted(signals.items())),
                training_approved=0, factual_accuracy_verified=False, canonical_write=False)


def load_plan(plan, checkout):
    if plan["format"] != "aha-historygo-connector-audit-v1":
        raise ValueError("Expected pinned History Go plan")
    sources = [s for s in plan["review_plan"]["sources"] if s["adapter"] == "fagverk"]
    if not 1 <= len(sources) <= 128:
        raise ValueError("Source count limit")
    total = 0
    result = []
    for source in sources:
        raw = read_blob(checkout, source["revision"], source["path"], source["git_blob"])
        total += len(raw)
        if total > 32_000_000:
            raise ValueError("Source byte limit")
        result.append((raw, source))
    return prepare(result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("checkout", type=Path)
    p.add_argument("--private-worksheet", type=Path)
    a = p.parse_args()
    try:
        packet = load_plan(json.loads(a.plan.read_text(encoding="utf-8")), a.checkout)
        if a.private_worksheet:
            write_private(a.private_worksheet,json.dumps(packet,ensure_ascii=False,indent=2)+"\n")
        print("AHA_DIALECTICAL_CURRICULUM "+json.dumps(summary(packet),sort_keys=True))
    except Exception as exc:
        print("Dialectical curriculum blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
