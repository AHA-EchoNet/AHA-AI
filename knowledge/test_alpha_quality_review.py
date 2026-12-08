import json
import unittest
from pathlib import Path
from alpha_quality_review import summarize

def fixture():
    return json.loads(Path(__file__).with_name("alpha-quality-snapshot-4.9.json").read_text())

class AlphaReviewTests(unittest.TestCase):
    def test_observed_results(self):
        r=summarize(fixture())
        self.assertTrue(r["technical_snapshot_green"])
        self.assertAlmostEqual(r["scaling_mean_test_rates"]["scale-base"],0.45)
        self.assertAlmostEqual(r["scaling_mean_test_rates"]["scale-large"],106/360)
        self.assertFalse(r["larger_model_improved"])
        self.assertIn("synthetic_abstention_target_not_met",r["blockers"])
        self.assertFalse(r["production_ready"])
        self.assertFalse(r["deployment_authorized"])

    def test_mismatched_counts_rejected(self):
        for change in (
            lambda x:x["evidence"]["domain"]["arms"][0].update(full_correct=72),
            lambda x:x["evidence"]["scaling"]["arms"][0].update(supervised_tokens=1),
            lambda x:x["evidence"]["scaling"]["arms"].pop(),
            lambda x:x["evidence"]["knowledge"].update(passed=156),
            lambda x:x["limitations"].clear(),
        ):
            x=fixture();change(x)
            with self.assertRaises(ValueError):
                summarize(x)

    def test_technical_failure_visible(self):
        x=fixture();x["evidence"]["micro"]["passed"]=94
        r=summarize(x)
        self.assertFalse(r["technical_snapshot_green"])
        self.assertIn("technical_suite_failure",r["blockers"])

    def test_perfect_synthetic_scores_never_authorize_production(self):
        x=fixture()
        for a in x["evidence"]["scaling"]["arms"]:
            a["test_correct"]=180
        for a in x["evidence"]["domain"]["arms"]:
            a.update(full_correct=72,answerable_correct=48,unknown_correct=24,complete_pairs=24)
        r=summarize(x)
        self.assertEqual(r["status"],"alpha_only")
        self.assertFalse(r["deployment_authorized"])
        self.assertIn("independent_real_world_exam_missing",r["blockers"])
