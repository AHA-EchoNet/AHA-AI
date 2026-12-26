"""Historical spelling study prompts anchored in original literary text.

Candidate spelling correspondences are not translations or reviewed glosses.
This module produces no trainer records and grants no permissions.
"""
from collections import Counter
from pilot_language_profile import WORD
from pilot_quality_audit import digest
from pilot_rights_registry import fingerprint

CORRESPONDENCES={
    "mig":"meg","dig":"deg","sig":"seg","efter":"etter","ogsaa":"også",
    "hvad":"hva","skulde":"skulle","maatte":"måtte","kunde":"kunne",
    "vilde":"ville","blev":"ble","saaledes":"således",
}
FORMAT="aha-historical-language-study-v1"


def prompts(text):
    if not isinstance(text,str) or not text.strip():
        raise ValueError("Original passage required")
    result=[]
    for m in WORD.finditer(text):
        original=m.group()
        hint=CORRESPONDENCES.get(original.casefold())
        if hint is None:
            continue
        result.append(dict(start=m.start(),end=m.end(),original=original,
                           spelling_candidate=hint,contextual_meaning="",
                           explanation="",decision="pending",reviewer="",
                           evidence_url="",evidence_sha256="",
                           context_checked=False,rights_checked=False))
    return result


def prepare(sheet):
    if sheet["format"]!="aha-literature-review-worksheet-v1":
        raise ValueError("Expected source-replayed literary worksheet")
    rows=[]
    seen=set()
    for work in sheet["works"]:
        for row in work["passages"]:
            item=row["item"]
            if (item["source"]!="literature" or row["risk"]=="red"
                    or item["locator"][0]!=work["path"]
                    or digest(item["text"])!=item["sha256"] or item["sha256"] in seen):
                raise ValueError("Unexpected passage identity")
            seen.add(item["sha256"])
            matches=prompts(item["text"])
            if not matches:
                continue
            rows.append(dict(source=dict(archive_sha256=sheet["archive_sha256"],
                member=work["path"],member_sha256=work["xml_sha256"],
                ordinal=item["locator"][1],passage_sha256=item["sha256"],
                group=item["group"],split=item["split"]),
                original_text=item["text"],annotations=matches,
                language_verified=False,training_approved=False))
    return dict(format=FORMAT,source_worksheet_sha256=fingerprint(sheet),
                rows=rows,original_text_modified=False,
                rights_verified=False,training_approved=0,training_started=False)


def summary(study):
    rows=study["rows"]
    return dict(passages=len(rows),works=len({r["source"]["member"] for r in rows}),
                groups=len({r["source"]["group"] for r in rows}),
                splits=dict(sorted(Counter(r["source"]["split"] for r in rows).items())),
                spelling_prompts=sum(len(r["annotations"]) for r in rows),
                distinct_spelling_candidates=len({a["spelling_candidate"] for r in rows for a in r["annotations"]}),
                reviewed_glosses=0,original_text_modified=False,
                rights_verified=False,training_approved=0,training_started=False)
