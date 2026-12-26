"""Editorial rubric aggregation; no release or training authorization."""
from statistics import median
from academy_writing_intake import CATEGORIES, exact, require, string, fingerprint
from alpha_quality_review import count

DIMENSIONS = ("meaning", "fidelity", "fluency", "method", "editorial")
CRITICAL = ("fabrication", "misquotation", "meaning_change")

def summarize_case(case):
    exact(case, ("id", "category", "reviews"))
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
    a, b = reviews[:2]
    disagreement = any(a[k] != b[k] for k in ("scores", "critical", "anchor"))
    require(len(reviews) == (3 if disagreement else 2))
    scores = {k: median([r["scores"][k] for r in reviews]) for k in DIMENSIONS}
    return dict(id=case["id"], category=case["category"], scores=scores,
                total=sum(scores.values()), disagreement=disagreement,
                critical={k:any(r["critical"][k] for r in reviews) for k in CRITICAL},
                anchor=all(r["anchor"] for r in reviews),
                review_sha256=fingerprint(reviews),
                independent_verification=False, production_ready=False,
                training_authorized=False)
