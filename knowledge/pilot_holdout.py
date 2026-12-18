"""Private evaluation candidates, never trainer input or automatic approval."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

from knowledge import split_for
from literature_intake import write_private
from pilot_quality_audit import digest, normalized_words
from pilot_rights_registry import fingerprint, load_pilot, archive_revisions
from samtale_probe import review_flags

VERSION = "6.1"
SOURCES = ("literature", "municipal")
SHINGLE = 8


def shingles(words):
    return {tuple(words[i:i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}


def normalized_group(item):
    return " ".join(item["group"].split()).casefold()


def prepare_holdout(pilot, candidates, revisions, *, per_source=60, per_group=6, literary_language_reserve=False):
    if type(per_source) is not int or not 1 <= per_source <= 1000:
        raise ValueError("Invalid source quota")
    if type(per_group) is not int or not 1 <= per_group <= per_source:
        raise ValueError("Invalid group quota")
    if type(literary_language_reserve) is not bool:
        raise ValueError("Invalid language reserve setting")
    pilot = list(pilot)
    groups = set()
    seen = set()
    phrases = set()
    for row in pilot:
        group = normalized_group(row)
        if row["sha256"] != digest(row["text"]) or split_for(group) != row["split"] or row["split"] not in ("train", "validation"):
            raise ValueError("Invalid pilot identity")
        groups.add(group)
        words = normalized_words(row["text"])
        seen.add(tuple(words))
        phrases.update(shingles(words))
    bins = defaultdict(list)
    excluded = Counter()
    candidate_ids = set()
    for row in candidates:
        source = row["source"]
        group = normalized_group(row)
        if source not in SOURCES:
            excluded["unsupported_source"] += 1
            continue
        if group in groups or split_for(group) != "test" or row["split"] != "test":
            excluded["group_overlap_or_wrong_split"] += 1
            continue
        if row["sha256"] != digest(row["text"]):
            raise ValueError("Candidate digest mismatch")
        words = normalized_words(row["text"])
        if len(words) < 12 or len(row["text"]) > 600 or review_flags(row["text"]):
            excluded["quality_or_privacy_warning"] += 1
            continue
        if row.get("language_hint") not in ("nb", "nb-NO", "nob"):
            if not (literary_language_reserve and source == "literature"
                    and row.get("language_hint") in (None, "", "missing", "und")):
                excluded["language_unconfirmed"] += 1
                continue
        key = tuple(words)
        if key in seen or shingles(words) & phrases:
            excluded["pilot_text_overlap"] += 1
            continue
        identity = fingerprint([source, row["locator"]])
        if identity in candidate_ids:
            raise ValueError("Repeated candidate locator")
        candidate_ids.add(identity)
        bins[source, group].append((identity, row))
    selected = []
    # Round robin across groups; deterministic within each group.
    for source in SOURCES:
        queues = [sorted(rows, key=lambda r:r[0])[:per_group]
                  for (s,g), rows in sorted(bins.items()) if s == source]
        count = 0
        for i in range(per_group):
            for queue in queues:
                if count >= per_source:
                    break
                if i >= len(queue):
                    continue
                ident, row = queue[i]
                words = normalized_words(row["text"])
                key = tuple(words)
                if key in seen or shingles(words) & phrases:
                    excluded["holdout_text_overlap"] += 1
                    continue
                seen.add(key)
                phrases.update(shingles(words))
                selected.append(dict(id="holdout:" + ident, item=row,
                                     review_status="pending", rights_verified=False,
                                     privacy_verified=False, evaluation_approved=False))
                count += 1
            if count >= per_source:
                break
    return dict(version=VERSION, format="aha-private-holdout-candidates-v1",
                pilot_inventory_sha256=fingerprint(sorted(pilot,key=lambda r:r["sha256"])),
                archive_revisions=dict(revisions), quotas=dict(per_source=per_source, per_group=per_group,
                            literary_language_reserve=literary_language_reserve),
                rows=selected, excluded=dict(sorted(excluded.items())),
                evaluation_approved=0, training_started=False)


def summary(plan):
    rows = plan["rows"]
    return dict(version=VERSION, candidates=len(rows),
                sources=dict(sorted(Counter(r["item"]["source"] for r in rows).items())),
                groups=len({(r["item"]["source"],normalized_group(r["item"])) for r in rows}),
                excluded=plan["excluded"],
                literary_language_reserve=sum(r["item"]["source"] == "literature" and
                    r["item"].get("language_hint") not in ("nb", "nb-NO", "nob") for r in rows),
                evaluation_approved=0, training_started=False,
                production_ready=False)


def collect_candidates(folder):
    from pilot_triage import literature, sha
    from sakspapir_probe import inspect
    rows = []
    def add(source, group, locator, language, text):
        if split_for(group) == "test":
            rows.append(dict(source=source, group=group, split="test",
                             locator=locator, language_hint=language, text=text,
                             sha256=digest(text), flags=review_flags(text)))
    for group, locator, language, text in literature(folder, held_out=True):
        add("literature", group, locator, language, text)
    def page(document, ordinal, language, text):
        if 90 <= len(text) <= 600:
            add("municipal", "municipal:" + sha(document), [document,ordinal], language,text)
    inspect(folder / "municipal", page_observer=page)
    return rows


def paired_losses(expected_ids, baseline, candidate):
    """Compare summed token NLL on exact same rows and token counts.

    This validates accounting only, not the model's execution or independence.
    """
    expected_ids = list(expected_ids)
    expected = set(expected_ids)
    if not expected or len(expected) != len(expected_ids):
        raise ValueError("Empty or repeated evaluation identities")
    def index(rows):
        result = {}
        for r in rows:
            if set(r) != {"id","tokens","nll_sum"} or r["id"] in result:
                raise ValueError("Unexpected or duplicate loss row")
            n, loss = r["tokens"], r["nll_sum"]
            if type(n) is not int or n <= 0 or type(loss) not in (float,int) or not math.isfinite(loss) or loss < 0:
                raise ValueError("Invalid loss")
            result[r["id"]] = (n,loss)
        if set(result) != expected:
            raise ValueError("Evaluation inventory mismatch")
        return result
    a,b = index(baseline),index(candidate)
    if any(a[k][0] != b[k][0] for k in expected):
        raise ValueError("Token count mismatch")
    tokens = sum(a[k][0] for k in expected)
    old = math.fsum(a[k][1] for k in sorted(expected))/tokens
    new = math.fsum(b[k][1] for k in sorted(expected))/tokens
    return dict(records=len(expected), tokens=tokens, baseline_nll=old,
                candidate_nll=new, delta_nll=new-old,
                improved=new<old, execution_verified=False,
                production_ready=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--private-holdout", type=Path)
    mode.add_argument("--public-aggregate-probe", action="store_true")
    p.add_argument("--literary-language-reserve", action="store_true")
    args = p.parse_args()
    pilot,revisions = load_pilot(args.folder)
    candidates = collect_candidates(args.folder)
    if archive_revisions(args.folder) != revisions:
        raise ValueError("Source changed during holdout selection")
    plan = prepare_holdout(pilot,candidates,revisions,
                           literary_language_reserve=args.literary_language_reserve)
    if args.private_holdout:
        write_private(args.private_holdout,json.dumps(plan,ensure_ascii=False,indent=2)+"\n")
    print("AHA_HOLDOUT "+json.dumps(summary(plan),sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit("Holdout preparation failed: "+type(exc).__name__)
