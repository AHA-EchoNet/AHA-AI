import copy
import json
from math import comb
import unittest

from knowledge import split_for
from pilot_batch_review import (assess, make_plan, ordered_review, plan_summary,
                                sample_size, verify_plan)
from pilot_quality_audit import digest

SEED = "a" * 64
GROUPS = {s: next("batch-fixture:" + str(i) for i in range(1000)
                  if split_for("batch-fixture:" + str(i)) == s)
          for s in ("train", "validation")}


def item(n, source="literature", split="train", text=None):
    text = text or "Dette er en fiktiv eksempelsetning med nummer %s." % n
    return dict(text=text, sha256=digest(text), source=source, split=split,
                group=GROUPS[split], locator=n, flags=[], language_hint="nb")


def accept(row):
    row.update(decision="accept", reviewer="Fixture reviewer", rights_basis="Synthetic fixture",
               reason="Reviewed in test")
    row["checks"] = dict.fromkeys(row["checks"], True)


class BatchReviewTests(unittest.TestCase):
    def test_sample_size_edge_cases(self):
        self.assertEqual(sample_size(0), 0)
        self.assertEqual(sample_size(1), 1)
        self.assertEqual(sample_size(10), 10)
        with self.assertRaises(ValueError):
            sample_size(-1)
        with self.assertRaises(ValueError):
            sample_size(100, 7)

    def test_exact_minimal_probability(self):
        for population in (21, 100, 1000, 10000):
            for strata in (1, 6):
                n = sample_size(population, strata)
                defects = (population + 19) // 20
                missed = comb(population - defects, n) if n <= population - defects else 0
                self.assertLessEqual(20 * strata * missed, comb(population, n))
                previous = n - 1
                self.assertGreater(20 * strata * comb(population - defects, previous),
                                   comb(population, previous))

    def test_familywise_correction(self):
        self.assertGreater(sample_size(10000, 6), sample_size(10000, 1))

    def test_deterministic_and_order_independent(self):
        rows = [item(i) for i in range(200)]
        p = make_plan(rows, SEED)
        self.assertEqual(p, make_plan(reversed(rows), SEED))
        self.assertNotEqual(p["strata"], make_plan(rows, "b" * 64)["strata"])

    def test_risk_and_split_strata(self):
        rows = [item(i) for i in range(200)]
        rows += [item(201, text="Jeg heter Testperson og går hjem nå."),
                 item(202, text="Dette er en mulig avbrutt setning"),
                 item(203, "speech", "validation")]
        summary = plan_summary(make_plan(rows, SEED))
        self.assertEqual(summary["population"], 203)
        self.assertEqual(summary["red"], 1)
        self.assertEqual(summary["yellow"], 1)
        self.assertEqual(summary["active_green_strata"], 2)
        self.assertEqual(summary["green_population"], 201)
        self.assertLess(summary["planned_reviews"], 203)

    def test_queue_contains_all_and_prioritizes_risk(self):
        rows = [item(i) for i in range(200)]
        red = item(201, text="Jeg heter Testperson og går hjem nå.")
        yellow = item(202, text="Dette er en mulig avbrutt setning")
        rows += [red, yellow]
        p = make_plan(rows, SEED)
        q = ordered_review(rows, p)
        self.assertEqual([r["item"]["sha256"] for r in q[:2]],
                         [red["sha256"], yellow["sha256"]])
        self.assertEqual({r["item"]["sha256"] for r in q}, {r["sha256"] for r in rows})
        self.assertTrue(all(r["decision"] == "pending" for r in q))

    def test_identity_integrity(self):
        x = item(1)
        with self.assertRaises(ValueError):
            make_plan([x, x], SEED)
        with self.assertRaises(ValueError):
            make_plan([dict(x, text="Altered.")], SEED)
        with self.assertRaises(ValueError):
            make_plan([dict(x, split="test")], SEED)
        with self.assertRaises(ValueError):
            make_plan([x], "short")

    def test_stale_and_tampered_plan(self):
        rows = [item(i) for i in range(100)]
        p = make_plan(rows, SEED)
        changed = copy.deepcopy(p)
        next(s for s in changed["strata"] if s["sample"])["sample"].pop()
        with self.assertRaises(ValueError):
            verify_plan(rows, changed)
        with self.assertRaises(ValueError):
            verify_plan(rows + [item(100)], p)
        with self.assertRaises(ValueError):
            verify_plan([dict(rows[0], locator="changed")] + rows[1:], p)

    def test_incomplete_sample_not_clear(self):
        rows = [item(i) for i in range(100)]
        p = make_plan(rows, SEED)
        receipt = assess(rows, p, ordered_review(rows, p))
        self.assertFalse(receipt["all_green_samples_complete_without_rejection"])
        self.assertEqual(receipt["bulk_approved"], 0)

    def test_no_approval_propagation(self):
        rows = [item(i) for i in range(200)]
        p = make_plan(rows, SEED)
        q = ordered_review(rows, p)
        sampled = {s for r in p["strata"] for s in r["sample"]}
        for row in q:
            if row["item"]["sha256"] in sampled:
                accept(row)
        before = copy.deepcopy(q)
        receipt = assess(rows, p, q)
        self.assertEqual(q, before)
        self.assertTrue(receipt["all_green_samples_complete_without_rejection"])
        self.assertGreater(sum(r["decision"] == "pending" for r in q), 0)
        self.assertEqual(receipt["bulk_approved"], 0)
        self.assertFalse(receipt["rights_verified"])
        self.assertFalse(receipt["training_started"])

    def test_rejected_sample(self):
        rows = [item(i) for i in range(100)]
        p = make_plan(rows, SEED)
        q = ordered_review(rows, p)
        q[0].update(decision="reject", reviewer="Fixture reviewer", reason="Fixture defect")
        receipt = assess(rows, p, q)
        self.assertFalse(receipt["all_green_samples_complete_without_rejection"])
        self.assertIn("rejection_detected", [r["sample_status"] for r in receipt["strata"]])

    def test_red_accept_requires_followup(self):
        rows = [item(1, text="Jeg heter Testperson og går hjem nå.")]
        p = make_plan(rows, SEED)
        q = ordered_review(rows, p)
        accept(q[0])
        receipt = assess(rows, p, q)
        self.assertEqual(receipt["red_accepted_requires_followup"], 1)
        self.assertTrue(receipt["all_flagged_reviewed"])
        self.assertFalse(receipt["all_green_samples_complete_without_rejection"])

    def test_review_integrity(self):
        rows = [item(1)]
        p = make_plan(rows, SEED)
        q = ordered_review(rows, p)
        with self.assertRaises(ValueError):
            assess(rows, p, [])
        q[0]["item"] = dict(q[0]["item"], locator="altered")
        with self.assertRaises(ValueError):
            assess(rows, p, q)

    def test_private_summary_no_evidence(self):
        rows = [item(1, text="Jeg heter Testperson og går hjem nå.")]
        p = make_plan(rows, SEED)
        for payload in (p, plan_summary(p), assess(rows, p, ordered_review(rows, p))):
            s = json.dumps(payload)
            self.assertNotIn("Testperson", s)
            self.assertNotIn("batch-fixture", s)
        self.assertNotIn(SEED, json.dumps(plan_summary(p)))

    def test_large_synthetic_population(self):
        rows = [item(i) for i in range(10000)]
        p = make_plan(rows, SEED)
        s = plan_summary(p)
        self.assertEqual(s["population"], 10000)
        self.assertEqual(s["green_sample"], sample_size(10000))
        self.assertEqual(s["red"], 0)
        self.assertEqual(s["yellow"], 0)
