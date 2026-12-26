"""Advisory curriculum lanes on existing pinned source-review candidates.

No new corpus format, no automatic rights clearance, no source text in report.
The existing source_review adapters remain the only approved export path.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from private_review_stage import read_blob, MAX_FILES, MAX_TOTAL_BYTES
from source_review import prepare, source_identity, ADAPTERS
from library_readiness import private_destination
from literature_intake import write_private
import aha_language
import aha_idiom


def inspect_source(raw, item):
    kind = item["adapter"]
    queue = prepare(raw, kind, item["repository"], item["revision"], item["path"])
    field = ADAPTERS[kind][2]
    decisions = queue[field]
    lanes = {}
    if kind == "language":
        entries = {r["id"]:r for r in json.loads(raw)["entries"]}
        for key in decisions:
            row = entries[key]
            lex = row.get("lexical") or {}
            tags = ["definition"]
            if lex.get("word_classes"):
                tags.append("word_class_candidate")
                if lex.get("classification_status") == "ordklasse_kildekontrollert":
                    tags.append("source_checked_word_class")
            if lex.get("domains"):
                tags.append("domain_candidate")
            if lex.get("register"):
                tags.append("register_candidate")
            if lex.get("etymology") and lex.get("etymology_sources"):
                tags.append("etymology_candidate")
            if row.get("related_cliche_ids"):
                tags.append("idiom_link_candidate")
            lanes[key] = tags
    elif kind == "idiom":
        entries = aha_idiom.candidates(json.loads(raw))
        for key in decisions:
            row = entries[key]
            tags = ["meaning_evidence"]
            if row["status"] not in aha_idiom.REVIEWED:
                tags.append("editorial_review_required")
            if row.get("variants"):
                tags.append("variant_candidate")
            if row.get("critical_analysis"):
                tags.append("critical_analysis_candidate")
            lanes[key] = tags
    elif kind == "writing":
        subject = item["path"].split("/")[1]
        for key in decisions:
            lanes[key] = ["teaching_passage", "subject:"+subject]
    else:
        raise ValueError("Unexpected language curriculum adapter")
    if set(lanes) != set(decisions) or any(
        d[k] is not False for d in decisions.values()
        for k in ("training_approved", "redistribution_approved", "public_content")):
        raise ValueError("Unexpected candidate or approval")
    counts = Counter(tag for tags in lanes.values() for tag in tags)
    combinations = Counter("+".join(sorted(tags)) for tags in lanes.values())
    return queue, dict(candidates=len(lanes), lanes=dict(sorted(counts.items())),
                       lane_combinations=dict(sorted(combinations.items())),
                       source_sha256=queue["sha256"], training_approved=0)


def build(plan, checkouts, out):
    out = private_destination(out)
    if set(plan) != {"format","sources"} or plan["format"] != "aha-private-review-plan-v1":
        raise ValueError("Expected existing review plan")
    sources = plan["sources"]
    if not isinstance(sources,list) or not 1 <= len(sources) <= MAX_FILES:
        raise ValueError("Source count limit")
    seen, blobs = set(), set()
    reports = []
    total = 0
    for item in sources:
        if set(item) != {"adapter","repository","revision","path","git_blob"}:
            raise ValueError("Unexpected source fields")
        kind, repo, rev, path, blob = (item[k] for k in
            ("adapter","repository","revision","path","git_blob"))
        source_identity(kind,repo,rev,path)
        import re
        if not isinstance(blob,str) or not re.fullmatch(r"[a-f0-9]{40}",blob):
            raise ValueError("Expected pinned blob")
        if (repo,path) in seen or blob in blobs:
            raise ValueError("Repeated source")
        seen.add((repo,path)); blobs.add(blob)
        raw = read_blob(checkouts[repo],rev,path,blob)
        total += len(raw)
        if total > MAX_TOTAL_BYTES:
            raise ValueError("Source byte limit")
        _, report = inspect_source(raw,item)
        reports.append(dict(adapter=kind,path=path,repository=repo,revision=rev,**report))
    summary = dict(format="aha-language-curriculum-audit-v1",files=len(reports),bytes=total,
                   candidates=sum(r["candidates"] for r in reports),
                   lanes=dict(sorted(sum((Counter(r["lanes"]) for r in reports),Counter()).items())),
                   lane_combinations=dict(sorted(sum((Counter(r["lane_combinations"]) for r in reports),Counter()).items())),
                   sources=reports,training_approved=0,source_text_exported=False,
                   production_ready=False)
    write_private(out,json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("--checkout",nargs=2,action="append",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if len(dict(a.checkout)) != len(a.checkout):
        p.error("Repeated checkout")
    try:
        report=build(json.loads(a.plan.read_text(encoding="utf-8")),dict(a.checkout),a.out)
        print("AHA_LANGUAGE_CURRICULUM "+json.dumps({k:report[k] for k in
            ("files","bytes","candidates","lanes","training_approved","production_ready")},sort_keys=True))
    except Exception as exc:
        print("Curriculum audit blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
