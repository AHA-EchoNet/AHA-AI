import copy
import json
import unittest
from academy_writing_curriculum import FIXTURE, validate, partition, report


class WritingCurriculumTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_balanced_split(self):
        p = partition(self.data)
        self.assertEqual((len(p["train"]), len(p["holdout"])), (16, 8))
        self.assertFalse({r["group"] for r in p["train"]} & {r["group"] for r in p["holdout"]})
        self.assertEqual(len({r["category"] for r in p["train"]}), 8)

    def test_report_never_approves_training(self):
        r = report(FIXTURE.read_bytes())
        self.assertEqual(r["training_approved"], 0)
        self.assertFalse(r["training_started"])
        self.assertFalse(r["independent_evaluation"])

    def test_group_leakage_rejected(self):
        self.data["examples"][-1]["group"] = self.data["examples"][0]["group"]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_text_leakage_rejected(self):
        self.data["examples"][-1]["brief"] = self.data["examples"][0]["brief"]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_authorization_rejected(self):
        for field in ("training_authorized", "independent_evaluation"):
            data = copy.deepcopy(self.data)
            data[field] = True
            with self.assertRaises(ValueError):
                validate(data)
        self.data["examples"][0]["training_approved"] = True
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_missing_expected_anchor_rejected(self):
        self.data["examples"][0]["required_after"] = "Ukjent tekst"
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unbalanced_split_rejected(self):
        self.data["examples"][-1]["split"] = "train"
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_identical_before_after_rejected(self):
        row = self.data["examples"][0]
        row["before"] = row["after"]
        with self.assertRaises(ValueError):
            validate(self.data)
