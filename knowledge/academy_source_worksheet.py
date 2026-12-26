"""Source evidence for municipal and speech candidates; no approval or export."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from knowledge import split_for
from academy_orthography_review import orthography, summarize as orthography_summary
from literature_intake import write_private
from pilot_quality_audit import audit,digest,normalized_words
from pilot_rights_registry import load_pilot,archive_revisions,fingerprint
from municipal_priority import prioritize as municipal_priority,standalone as municipal_standalone,warnings
from speech_priority import prioritize as speech_priority,standalone as speech_standalone,load_metadata,METADATA_SHA
from sakspapir_probe import inspect
from samtale_probe import review_flags

MUNICIPAL_SHA="fac1f1f3a7409ad4933e282fda1f416fc1f4d2c80fa8acf98d7de1eb815e343e"


def municipal_sheet(path,items,*,reader=inspect):
    items=list(items)
    wanted={}
    for row,risk in zip(items,audit(items)):
        locator=tuple(row["locator"])
        if (row["source"]!="municipal" or risk["level"]!="green" or warnings(row["text"])
                or len(locator)!=2 or not isinstance(locator[0],str)
                or type(locator[1]) is not int or locator[1]<1 or locator in wanted):
            raise ValueError("Unexpected municipal candidate")
        wanted[locator]=row
    found=[]
    def observe(document,ordinal,lang,text):
        key=(document,ordinal)
        if key not in wanted:
            return
        row=wanted.pop(key)
        group="municipal:"+digest(document)
        if (row["text"]!=text or row["sha256"]!=digest(text)
                or lang!="nb" or row["language_hint"]!=lang
                or row["group"]!=group or row["split"]!=split_for(group)):
            raise ValueError("Municipal page provenance mismatch")
        found.append(dict(item=row,orthography=orthography(row["text"],row["language_hint"]),
                          decision="pending",reviewer="",reason="",
                          checks=dict.fromkeys(("document_identity","page_text","ocr_quality",
                            "language","privacy","rights"),False)))
    report=reader(path,page_observer=observe)
    if wanted or report["archive_sha256"]!=MUNICIPAL_SHA:
        raise ValueError("Municipal archive or locator mismatch")
    return dict(format="aha-municipal-review-v1",archive_sha256=MUNICIPAL_SHA,
                rows=sorted(found,key=lambda r:r["item"]["sha256"]),training_approved=0)


def speech_sheet(items,metadata):
    items=list(items)
    if any(r["source"]!="speech" for r in items):
        raise ValueError("Unexpected non-speech candidate")
    # Reuse the exact source/speaker checks and bounded priority selector.
    selected,_,report=speech_priority(items,metadata)
    if {r["sha256"] for r in selected}!={r["sha256"] for r in items}:
        raise ValueError("Candidate outside bounded speech priority")
    rows=[]
    for item in selected:
        m=metadata[item["locator"]]
        if review_flags(item["text"]) or item["language_hint"]!="nb":
            raise ValueError("Speech review warning")
        rows.append(dict(item=item,orthography=orthography(item["text"],item["language_hint"]),
                         metadata_speaker=m["speaker_id"],
                         metadata_recording=m["source_file_id"],metadata_orthography=m["orthography"],
                         decision="pending",reviewer="",reason="",
                         checks=dict.fromkeys(("recording_identity","transcript_accuracy",
                           "language","privacy","consent","rights"),False)))
    return dict(format="aha-speech-review-v1",metadata_sha256=METADATA_SHA,
                rows=rows,metadata_split_checked=True,consent_verified=False,
                audio_reviewed=False,training_approved=0)


def summary(sheet):
    rows=sheet["rows"]
    return dict(format=sheet["format"],passages=len(rows),
                exact_passages_replayed=len(rows),
                splits=dict(Counter(r["item"]["split"] for r in rows)),
                groups=len({r["item"]["group"] for r in rows}),
                words=sum(len(normalized_words(r["item"]["text"])) for r in rows),
                metadata_speakers=len({r["metadata_speaker"] for r in rows if "metadata_speaker" in r}),
                language_hints=dict(Counter(r["item"]["language_hint"] for r in rows)),
                orthography=orthography_summary(r["orthography"] for r in rows),
                training_approved=0,training_started=False,rights_verified=False,
                privacy_verified=False,audio_reviewed=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("source",choices=("municipal","speech"))
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--private-worksheet",type=Path)
    mode.add_argument("--public-aggregate-probe",action="store_true")
    a=p.parse_args()
    try:
        if a.private_worksheet:
            items,revisions=load_pilot(a.folder)
        if a.source=="municipal":
            if a.public_aggregate_probe:
                items,_,_=municipal_standalone(a.folder)
            selected,_,_=municipal_priority(items)
            sheet=municipal_sheet(a.folder/"municipal",selected)
        else:
            metadata=load_metadata(a.folder/"speech")
            if a.public_aggregate_probe:
                items=speech_standalone(metadata)
            selected,_,_=speech_priority(items,metadata)
            sheet=speech_sheet(selected,metadata)
        if a.private_worksheet:
            if archive_revisions(a.folder)!=revisions:
                raise ValueError("Archive changed during review")
            sheet["inventory_sha256"]=fingerprint(sorted(items,key=lambda r:r["sha256"]))
            sheet["archive_revisions"]=revisions
            write_private(a.private_worksheet,json.dumps(sheet,ensure_ascii=False,indent=2)+"\n")
        print("AHA_SOURCE_WORKSHEET "+json.dumps(dict(summary(sheet),
              mode="standalone_probe" if a.public_aggregate_probe else "mixed_pilot"),sort_keys=True))
    except Exception as exc:
        print("Source review blocked: "+type(exc).__name__,file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
