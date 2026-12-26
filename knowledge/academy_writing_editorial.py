"""Editorial rubric aggregation; no release or training authorization."""
from statistics import median
from hashlib import sha256
from academy_writing_intake import CATEGORIES, exact, require, string, fingerprint
from alpha_quality_review import count

DIMENSIONS = ("meaning", "fidelity", "fluency", "method", "editorial")
CRITICAL = ("fabrication", "misquotation", "meaning_change")

RESPONSE_STATUSES = ("answered", "blank", "abstention")

def response_metadata(text, abstained=False):
    """Create metadata locally; never return the response text."""
    require(isinstance(text, str) and type(abstained) is bool)
    require(not abstained or bool(text.strip()))
    return dict(status="abstention" if abstained else
                ("answered" if text.strip() else "blank"),
                sha256=sha256(text.encode("utf-8")).hexdigest())

def summarize_case(case):
    require(isinstance(case, dict))
    has_response = "response" in case
    exact(case, ("id", "category", "reviews", "response") if has_response
          else ("id", "category", "reviews"))
    status = "unrecorded"
    if has_response:
        response = case["response"]
        exact(response, ("status", "sha256"))
        status, digest = response["status"], response["sha256"]
        require(status in RESPONSE_STATUSES)
        require(isinstance(digest, str) and len(digest) == 64
                and all(c in "0123456789abcdef" for c in digest))
        if digest == sha256(b"").hexdigest():
            require(status == "blank")
    string(case["id"], 200)
    require(case["category"] in CATEGORIES)
    reviews = case["reviews"]
    require(isinstance(reviews, list) and len(reviews) in (2, 3))
    names = set()
    for review in reviews:
        exact(review, ("reviewer", "scores", "critical", "anchor"))
        name = string(review["reviewer"], 200).casefold()
        require(name not in names)
        names.add(name)
        exact(review["scores"], DIMENSIONS)
        for value in review["scores"].values():
            count(value, 4)
        exact(review["critical"], CRITICAL)
        require(all(type(v) is bool for v in review["critical"].values()))
        require(type(review["anchor"]) is bool)
        if status == "blank":
            require(all(v == 0 for v in review["scores"].values())
                    and not review["anchor"]
                    and not any(review["critical"].values()))
    a, b = reviews[:2]
    disagreement = any(a[k] != b[k] for k in ("scores", "critical", "anchor"))
    require(len(reviews) == (3 if disagreement else 2))
    scores = {k: median([r["scores"][k] for r in reviews]) for k in DIMENSIONS}
    return dict(id=case["id"], category=case["category"], scores=scores,
                total=sum(scores.values()), disagreement=disagreement,
                critical={k:any(r["critical"][k] for r in reviews) for k in CRITICAL},
                anchor=all(r["anchor"] for r in reviews),
                response_status=status,
                response_sha256=case["response"]["sha256"] if has_response else None,
                review_sha256=fingerprint(reviews),
                independent_verification=False, production_ready=False,
                training_authorized=False)


def summarize_exam(cases):
    """Aggregate one blinded arm; no proof of reviewer independence."""
    require(isinstance(cases, list) and len(cases) == 48)
    rows = [summarize_case(c) for c in cases]
    require(len({r["id"].strip() for r in rows}) == 48)
    def aggregate(group):
        n = len(group)
        return dict(cases=n, mean_total=sum(r["total"] for r in group)/n,
                    dimensions={k:sum(r["scores"][k] for r in group)/n for k in DIMENSIONS},
                    critical_cases=sum(any(r["critical"].values()) for r in group),
                    critical_counts={k:sum(r["critical"][k] for r in group) for k in CRITICAL},
                    anchors=sum(r["anchor"] for r in group),
                    response_counts={k:sum(r["response_status"] == k for r in group)
                                     for k in (*RESPONSE_STATUSES, "unrecorded")},
                    disagreements=sum(r["disagreement"] for r in group))
    groups = {k:[r for r in rows if r["category"] == k] for k in sorted(CATEGORIES)}
    require(all(len(g) == 6 for g in groups.values()))
    return dict(format="aha-writing-editorial-summary-v1",
                overall=aggregate(rows), categories={k:aggregate(g) for k,g in groups.items()},
                review_sha256=fingerprint(sorted(rows,key=lambda r:r["id"])),
                independent_verification=False, production_ready=False,
                training_authorized=False)


def compare_exams(arms, baseline):
    """Compare matched reviewed cases, not independently verified competence."""
    require(isinstance(arms, dict) and len(arms) >= 2 and baseline in arms)
    summaries, inventories = {}, {}
    for name, arm in arms.items():
        string(name, 200)
        exact(arm, ("revision", "exam_sha256", "cases"))
        string(arm["revision"], 200)
        digest = arm["exam_sha256"]
        require(isinstance(digest, str) and len(digest)==64
                and all(c in "0123456789abcdef" for c in digest))
        summaries[name] = summarize_exam(arm["cases"])
        counts = summaries[name]["overall"]["response_counts"]
        require(counts["unrecorded"] in (0, 48))
        inventories[name] = (digest, sorted((c["id"],c["category"]) for c in arm["cases"]))
    require(all(v == inventories[baseline] for v in inventories.values()))
    base = summaries[baseline]["overall"]
    require(all(s["overall"]["response_counts"]["unrecorded"] ==
                base["response_counts"]["unrecorded"] for s in summaries.values()))
    comparisons = {}
    for name, report in summaries.items():
        current = report["overall"]
        comparisons[name] = dict(revision=arms[name]["revision"],
            mean_total_delta=current["mean_total"]-base["mean_total"],
            critical_cases_delta=current["critical_cases"]-base["critical_cases"],
            anchors_delta=current["anchors"]-base["anchors"],
            response_count_deltas={k:current["response_counts"][k]-base["response_counts"][k]
                                   for k in (*RESPONSE_STATUSES, "unrecorded")},
            dimension_deltas={k:current["dimensions"][k]-base["dimensions"][k] for k in DIMENSIONS},
            category_deltas={k:report["categories"][k]["mean_total"]-
                             summaries[baseline]["categories"][k]["mean_total"] for k in CATEGORIES})
    return dict(format="aha-writing-editorial-comparison-v1", baseline=baseline,
                exam_sha256=inventories[baseline][0], summaries=summaries,
                comparisons=comparisons, independent_verification=False,
                production_ready=False, training_authorized=False)


# Reuse the exact PR #5 lexical overlap implementation, not another scanner.
OVERLAP_REVISION = "c48763fd4b884b0d28b1b7ca4265e4d0950d29af"
OVERLAP_BLOBS = {
    "overlap.py": "d463f6683ef9fa8e2e5e679eebf5094719ca3d5d",
    "catalog.py": "5fa2fd01a5bb6904386cf6c780f2f72176d9dcb6",
    "places.py": "2f95aa3c40d66a5519fb5a62dba5239524af8e61",
    "inventory.py": "2d5b04749b3262cbf5c2d14d7d2dd0c7e9205eab",
}
PRIOR_PARTITIONS = {"train", "development", "source_inventory"}


def _pinned_overlap(rows, code_dir):
    """Run only the four pinned upstream blobs in a disposable interpreter."""
    import hashlib
    import json
    from pathlib import Path
    import subprocess
    import sys
    from tempfile import TemporaryDirectory

    with TemporaryDirectory(prefix="aha-overlap-") as temp:
        for name, expected in OVERLAP_BLOBS.items():
            raw = (Path(code_dir) / name).read_bytes()
            require(hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest() == expected)
            (Path(temp) / name).write_bytes(raw)
        script = ("import json,sys; sys.path.insert(0,sys.argv[1]); "
                  "from overlap import measure; "
                  "print(json.dumps(measure(json.load(sys.stdin))))")
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", script, temp],
                                input=json.dumps(rows, ensure_ascii=False),
                                encoding="utf-8", capture_output=True, timeout=120)
        require(result.returncode == 0)
        return json.loads(result.stdout)


def overlap_preflight(cases, prior, code_dir):
    """Private lexical screen; no raw text, IDs, or approval in the receipt.

    Prior rows must cover training, examined development and source inventory.
    Caller must independently verify completeness, rights and semantic overlap.
    """
    import re
    from collections import Counter

    require(isinstance(cases, list) and len(cases) == 48)
    require(isinstance(prior, list) and bool(prior))
    rows, groups, partitions = [], set(), Counter()

    def group_id(value):
        value = string(value, 200)
        require(bool(re.fullmatch(r"[A-Za-z0-9_.:/-]+", value)))
        return value

    def texts(value):
        require(isinstance(value, list) and 1 <= len(value) <= 100)
        for item in value:
            string(item, 160000)
            require(bool(re.search(r"[^\W_]", item)))
        return value

    for record in prior:
        exact(record, ("partition", "group", "texts"))
        require(isinstance(record["partition"], str)
                and record["partition"] in PRIOR_PARTITIONS)
        partitions[record["partition"]] += 1
        groups.add(group_id(record["group"]))
        rows.extend(("prior", t) for t in texts(record["texts"]))
    require(set(partitions) == PRIOR_PARTITIONS)

    ids, candidate_groups, coverage = set(), set(), Counter()
    group_conflicts = 0
    for i, case in enumerate(cases):
        exact(case, ("id", "category", "group", "texts"))
        ident = string(case["id"], 200)
        require(ident == case["id"] and ident not in ids)
        ids.add(ident)
        require(isinstance(case["category"], str) and case["category"] in CATEGORIES)
        coverage[case["category"]] += 1
        group = group_id(case["group"])
        group_conflicts += int(group in groups or group in candidate_groups)
        candidate_groups.add(group)
        rows.extend((f"case-{i}", t) for t in texts(case["texts"]))
    require(coverage == Counter(dict.fromkeys(CATEGORIES, 6)))

    report = _pinned_overlap(rows, code_dir)
    banks = report["banks"]
    require(set(banks) == {"prior"} | {f"case-{i}" for i in range(48)})
    candidate_banks = [banks[f"case-{i}"] for i in range(48)]
    exact_count = sum(b.get("other", 0) > 0 for b in candidate_banks)
    partial_count = sum(b.get("partial_other", 0) > 0 for b in candidate_banks)
    overlap_count = sum(b.get("other", 0) > 0 or b.get("partial_other", 0) > 0
                        for b in candidate_banks)
    return dict(format="aha-writing-overlap-preflight-v1",
                algorithm_revision=OVERLAP_REVISION,
                exam_sha256=fingerprint(cases), prior_sha256=fingerprint(prior),
                tasks=48, prior_records=dict(partitions),
                exact_overlap_cases=exact_count, partial_overlap_cases=partial_count,
                lexical_overlap_cases=overlap_count, source_group_conflicts=group_conflicts,
                screen_clear=not (overlap_count or group_conflicts),
                inventory_completeness_verified=False, semantic_independence_verified=False,
                independent_verification=False, production_ready=False,
                training_authorized=False)


def compare_preflighted_exams(arms, baseline, cases, prior, code_dir, *, frozen_prior_sha256):
    """Recompute private preflight and bind all arms to the same case set."""
    receipt = overlap_preflight(cases, prior, code_dir)
    require(receipt["screen_clear"] and receipt["prior_sha256"] == frozen_prior_sha256)
    inventory = sorted((c["id"], c["category"]) for c in cases)
    require(isinstance(arms, dict) and baseline in arms)
    for arm in arms.values():
        exact(arm, ("revision", "exam_sha256", "cases"))
        require(arm["exam_sha256"] == receipt["exam_sha256"])
        require(sorted((c["id"], c["category"]) for c in arm["cases"]) == inventory)
        require(all("response" in c for c in arm["cases"]))
    report = compare_exams(arms, baseline)
    report["overlap_preflight"] = receipt
    return report
