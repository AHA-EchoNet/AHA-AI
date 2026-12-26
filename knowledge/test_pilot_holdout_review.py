import copy
import json
import unittest
from datetime import date
from pilot_holdout import prepare_holdout
from pilot_holdout_review import CHECKS, prepare_review, verify_review
from test_pilot_holdout import row
from test_pilot_rights_registry import REVISIONS

TODAY = date(2026, 12, 12)


class HoldoutReviewTests(unittest.TestCase):
    def setUp(self):
        candidates = [row(i, source="literature" if i < 12 else "municipal",
                          group=i % 5) for i in range(24)]
        self.plan = prepare_holdout([row(100, "train"), row(101, "validation")],
                                    candidates, REVISIONS)

    def approved(self):
        review = prepare_review(self.plan)
        for r in review["rows"]:
            r.update(decision="accept", reviewer="Independent fixture", basis="Synthetic evidence",
                     evidence_url="https://example.invalid/fixture",
                     evidence_sha256="a"*64, reviewed_on=TODAY.isoformat(),
                     checks=dict.fromkeys(CHECKS, True))
        return review

    def test_pending_blocks_training(self):
        result = verify_review(self.plan, prepare_review(self.plan), today=TODAY)
        self.assertFalse(result["recorded_review_thresholds_met"])
        self.assertEqual(result["accepted"], [])
        self.assertFalse(result["training_authorized"])

    def test_complete_attestations_do_not_authorize_training(self):
        review = self.approved()
        result = verify_review(self.plan, review, today=TODAY)
        self.assertTrue(result["recorded_review_thresholds_met"])
        self.assertEqual(len(result["accepted"]), 24)
        self.assertFalse(result["independent_verification"])
        self.assertFalse(result["training_authorized"])
        self.assertNotIn(self.plan["rows"][0]["item"]["text"], json.dumps(result))

    def test_changed_plan_and_duplicate_decisions_rejected(self):
        review = self.approved()
        for bad in (dict(review, plan_sha256="bad"), dict(review, rows=review["rows"][:-1]),
                    dict(review, rows=review["rows"][:-1]+review["rows"][:1])):
            with self.assertRaises(ValueError):
                verify_review(self.plan, bad, today=TODAY)

    def test_missing_rights_expired_and_same_reviewer_rejected(self):
        for field, value in (("basis", ""), ("valid_until", "2026-12-11"),
                             ("reviewed_on", "2026-12-13"), ("evidence_url", "http://example.invalid")):
            review = self.approved()
            review["rows"][0][field] = value
            with self.assertRaises(ValueError):
                verify_review(self.plan, review, today=TODAY)
        with self.assertRaises(ValueError):
            verify_review(self.plan, self.approved(), today=TODAY,
                          training_reviewers=[" independent FIXTURE "])

    def test_individual_checks_and_source_diversity(self):
        review = self.approved()
        review["rows"][0]["checks"]["privacy"] = False
        with self.assertRaises(ValueError):
            verify_review(self.plan, review, today=TODAY)
        review = self.approved()
        sources = {r["id"]:r["item"]["source"] for r in self.plan["rows"]}
        for r in review["rows"]:
            if sources[r["id"]] == "municipal":
                r["decision"] = "pending"
        result = verify_review(self.plan, review, today=TODAY)
        self.assertIn("evaluation_source_diversity_below_minimum", result["blockers"])


if __name__ == "__main__":
    unittest.main()
