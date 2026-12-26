"""Prepare exact literary passage evidence for individual local review.

Bibliography and catalogue license are evidence prompts, not approval.
The standalone public probe is NOT the mixed-source pilot inventory.
"""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from literature_intake import (archive_bytes,digest,xml_members,passages,
    write_private,TEI,EXTERNAL_DTD,CATALOGUE)
from literature_archive_probe import metadata,PINNED_SHA256
from literature_crosswalk import match
from literature_priority import eligible_paths,literary_probe,prioritize
from pilot_quality_audit import audit,normalized_words
from pilot_rights_registry import fingerprint,load_pilot,archive_revisions
from knowledge import split_for
from academy_orthography_review import orthography, summarize as orthography_summary
from academy_historical_language import prepare as historical_prepare, summary as historical_summary
from academy_context_language import prepare as context_prepare, summary as context_summary
from academy_semantic_contrast import review_routes as semantic_prepare, summary as semantic_summary
from academy_concept_network import prepare as concept_prepare, summary as concept_summary
from academy_concept_dialectical import prepare as dialectical_prepare, summary as dialectical_summary, template as dialectical_template

CHECKS=("work_identity","edition","body_text","language","privacy","rights","quality")


def worksheet(raw,items,crosswalk,*,expected_sha=PINNED_SHA256):
    if digest(raw)!=expected_sha or crosswalk["archive_sha256"]!=expected_sha:
        raise ValueError("Archive binding mismatch")
    items=list(items)
    risks=audit(items)
    if len({r["sha256"] for r in items})!=len(items):
        raise ValueError("Duplicate candidate")
    wanted=defaultdict(list)
    for row,risk in zip(items,risks):
        if row["source"]!="literature" or risk["level"]=="red":
            raise ValueError("Nonliterary or blocked candidate")
        path,index=row["locator"]
        if type(index) is not int or index<1:
            raise ValueError("Invalid passage locator")
        wanted[path].append((row,risk))
    hints={r["archive_path"]:r for r in crosswalk["works"] if "archive_path" in r}
    works=[]
    for path,data in xml_members(raw):
        if path not in wanted:
            continue
        parsed,_=passages(data)
        if any("work_index" in p for p in parsed):
            raise ValueError("Grouped work requires separate review")
        by_index={p["index"]:p for p in parsed}
        authors,lang,rights,_,status,front=metadata(data)
        names=front or authors
        if status=="conflict" or len(names)!=1:
            raise ValueError("Unresolved author identity")
        group="literature:"+digest(next(iter(names)).encode())
        root=ET.fromstring(EXTERNAL_DTD.sub("",data.decode("utf-8-sig"),count=1))
        ns=TEI if root.tag==TEI+"TEI" else ""
        def fields(path):
            return sorted(set(" ".join(" ".join(n.itertext()).split())[:500]
                              for n in root.findall(path) if " ".join(n.itertext()).strip()))[:12]
        header=f"./{ns}teiHeader/{ns}fileDesc"
        titles=fields(f"{header}/{ns}titleStmt/{ns}title")
        dates=fields(f"{header}/{ns}sourceDesc//{ns}date")
        bibliography=fields(f"{header}/{ns}sourceDesc//{ns}title")
        licence=fields(f"{header}/{ns}publicationStmt/{ns}availability")
        hint=hints.get(path)
        if hint and hint["xml_sha256"]!=digest(data):
            raise ValueError("Crosswalk member changed")
        rows=[]
        for item,risk in wanted.pop(path):
            p=by_index.get(item["locator"][1])
            if (p is None or p["text"]!=item["text"] or p["sha256"]!=item["sha256"]
                    or item["group"]!=group or item["split"]!=split_for(group)
                    or item["language_hint"]!=lang):
                raise ValueError("Source passage mismatch")
            rows.append(dict(item=item,risk=risk["level"],reasons=risk["reasons"],
                             words=len(normalized_words(item["text"])),
                             orthography=orthography(item["text"],item["language_hint"]),decision="pending",
                             checks=dict.fromkeys(CHECKS,False),reviewer="",reason=""))
        works.append(dict(path=path,xml_sha256=digest(data),author_labels=sorted(names),
                          titles=titles,bibliography=bibliography,source_dates=dates,
                          availability_text=licence,language_hint=lang,rights_metadata=rights,
                          publisher_hint=hint,passages=rows,edition_verified=False,
                          rights_verified=False))
    if wanted:
        raise ValueError("Missing source members")
    return dict(format="aha-literature-review-worksheet-v1",archive_sha256=expected_sha,
                catalogue=CATALOGUE,inventory_sha256=fingerprint(sorted(items,key=lambda r:r["sha256"])),
                works=works,training_approved=0,training_started=False)


def summary(sheet):
    works=sheet["works"]
    rows=[r for w in works for r in w["passages"]]
    return dict(works=len(works),passages=len(rows),
                splits=dict(Counter(r["item"]["split"] for r in rows)),
                groups=len({r["item"]["group"] for r in rows}),
                language_hints=dict(Counter(r["item"]["language_hint"] for r in rows)),
                risk=dict(Counter(r["risk"] for r in rows)),
                works_with_header_title=sum(bool(w["titles"]) for w in works),
                works_with_bibliographic_title=sum(bool(w["bibliography"]) for w in works),
                works_with_source_dates=sum(bool(w["source_dates"]) for w in works),
                works_with_availability_text=sum(bool(w["availability_text"]) for w in works),
                works_with_publisher_match=sum(bool(w["publisher_hint"] and
                    w["publisher_hint"].get("author_exact") and
                    w["publisher_hint"].get("alternative_title_candidate")) for w in works),
                exact_passages_replayed=len(rows),orthography=orthography_summary(r["orthography"] for r in rows),
                training_approved=0,training_started=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--private-worksheet",type=Path)
    mode.add_argument("--private-historical-study",type=Path)
    mode.add_argument("--private-context-study",type=Path)
    mode.add_argument("--private-semantic-review",type=Path)
    mode.add_argument("--private-concept-review",type=Path)
    mode.add_argument("--private-concept-dialectic",type=Path)
    mode.add_argument("--public-literature-probe",action="store_true")
    a=p.parse_args()
    try:
        raw=archive_bytes(a.folder/"literature")
        catalog=json.loads(Path(__file__).with_name("literature-publisher-crosswalk-5.1.json").read_text(encoding="utf-8"))
        crosswalk=match(raw,catalog)
        paths=eligible_paths(crosswalk)
        if a.public_literature_probe:
            items=literary_probe(a.folder,paths,validation_reserve=True,training_reserve=True)
            label="standalone_literary_probe"
        else:
            items,revisions=load_pilot(a.folder)
            if revisions["literature"]!=PINNED_SHA256:
                raise ValueError("Literature archive changed")
            label="mixed_pilot_priority_literature"
        chosen,_=prioritize(items,paths,validation_reserve=True,training_reserve=True)
        sheet=worksheet(raw,chosen,crosswalk)
        historical=historical_prepare(sheet)
        contextual=context_prepare(sheet)
        semantic=semantic_prepare(sheet)
        concepts=concept_prepare(sheet)
        dialectical=dialectical_prepare(sheet)
        if a.private_worksheet or a.private_historical_study or a.private_context_study or a.private_semantic_review or a.private_concept_review or a.private_concept_dialectic:
            if archive_revisions(a.folder)!=revisions:
                raise ValueError("Archives changed during preparation")
            if a.private_worksheet:
                write_private(a.private_worksheet,json.dumps(sheet,ensure_ascii=False,indent=2)+"\n")
            elif a.private_historical_study:
                write_private(a.private_historical_study,json.dumps(historical,ensure_ascii=False,indent=2)+"\n")
            elif a.private_context_study:
                write_private(a.private_context_study,json.dumps(contextual,ensure_ascii=False,indent=2)+"\n")
            elif a.private_semantic_review:
                write_private(a.private_semantic_review,json.dumps(semantic,ensure_ascii=False,indent=2)+"\n")
            elif a.private_concept_review:
                write_private(a.private_concept_review,json.dumps(concepts,ensure_ascii=False,indent=2)+"\n")
            else:
                write_private(a.private_concept_dialectic,json.dumps(dict(packet=dialectical,decisions=dialectical_template(dialectical)),ensure_ascii=False,indent=2)+"\n")
        print("AHA_LITERARY_WORKSHEET "+json.dumps(dict(summary(sheet),mode=label,historical_study=historical_summary(historical),contextual_study=context_summary(contextual),semantic_study=semantic_summary(semantic),concept_study=concept_summary(concepts),dialectical_study=dialectical_summary(dialectical)),sort_keys=True))
    except Exception as exc:
        print("Literary review blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
