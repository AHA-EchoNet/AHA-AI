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
