import json
import unittest
from unittest.mock import patch
from academy_training_preflight import check
from pilot_training_plan import config


class TrainingPreflightTests(unittest.TestCase):
    def fixture(self):
        stats=dict(records=100,groups=10,target_tokens=400,windows=100,sha256="private digest")
        plan=dict(pilot_data_thresholds_met=True,training_started=False,
                  splits=dict(train=stats,validation=dict(stats,records=20,groups=3)))
        binding=dict(recorded_attestations_checked=True,production_ready=False,
                     evaluation_records=20,evaluation_groups=3,private_locator="hidden")
        return plan,{"merges":["private token"]},{"train.jsonl":"private text","validation.jsonl":"private validation"},binding

    def test_returns_counts_not_private_data_or_authorization(self):
        with patch("academy_training_preflight.from_archives",return_value=self.fixture()) as gate:
            report=check(*range(6),config())
        gate.assert_called_once_with(*range(6),config())
        self.assertTrue(report["recorded_requirements_met"])
        self.assertFalse(report["model_training_started"])
        self.assertFalse(report["training_authorized"])
        self.assertFalse(report["production_ready"])
        self.assertNotIn("private",json.dumps(report))
        self.assertEqual(report["splits"]["train"]["records"],100)

    def test_no_success_when_evidence_replay_blocks(self):
        with patch("academy_training_preflight.from_archives",side_effect=ValueError("unapproved")):
            with self.assertRaises(ValueError):
                check(*range(6),config())

    def test_reject_holdout_leak_and_missing_tokenizer(self):
        plan,tok,files,binding=self.fixture()
        for candidate in ((plan,None,files,binding),
                          (plan,tok,{**files,"test.jsonl":"hidden"},binding),
                          (dict(plan,training_started=True),tok,files,binding)):
            with patch("academy_training_preflight.from_archives",return_value=candidate):
                with self.assertRaises(ValueError):
                    check(*range(6),config())


if __name__=="__main__":
    unittest.main()
