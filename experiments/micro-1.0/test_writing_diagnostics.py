import unittest
from writing_diagnostics import diagnostics, overlap, evaluate, fingerprint


class WritingDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.task=dict(id="h1",category="precision",brief="Det var 18 reparasjoner.",
                       before="Det var 18 kunder.",after="Det var 18 reparasjoner.",
                       feedback="Rett måleenheten.",required_after="18 reparasjoner")
        self.parts=dict(train=[dict(after="En annen tekst.")],holdout=[self.task])
        self.report=dict(format="aha-writing-micro-3.2",mode="synthetic-only",
                         production_ready=False,independent_evaluation=False,
                         train_sha256=fingerprint(self.parts["train"]),
                         holdout_sha256=fingerprint(self.parts["holdout"]),
                         before=dict(generation=dict(rows=[dict(id="h1",text="",valid_utf8=False)])),
                         after=dict(generation=dict(rows=[dict(id="h1",text=self.task["after"],valid_utf8=True)])))

    def test_copy_control_not_confused_with_correct_revision(self):
        result=evaluate(self.report,self.parts)
        self.assertEqual(result["results"]["copy_control"]["summary"]["unchanged"],1)
        self.assertEqual(result["results"]["copy_control"]["summary"]["anchors"],0)
        self.assertEqual(result["results"]["after"]["summary"]["anchors"],1)

    def test_empty_invalid_output(self):
        result=evaluate(self.report,self.parts)
        self.assertEqual(result["results"]["before"]["summary"]["nonempty"],0)
        self.assertEqual(result["results"]["before"]["summary"]["mean_reference_overlap"],0)

    def test_repeat_and_numeric_flags(self):
        r=diagnostics(self.task,"99 nye ord. 99 nye ord.",set())
        self.assertGreater(r["repeated_trigram_fraction"],0)
        self.assertEqual(r["novel_numeric_strings"],["99"])

    def test_training_copy_flag(self):
        r=diagnostics(self.task,"En annen tekst.",{"en annen tekst"})
        self.assertTrue(r["exact_training_revision"])

    def test_overlap_multiset(self):
        self.assertAlmostEqual(overlap("ord ord","ord"),2/3)

    def test_digest_mismatch(self):
        self.report["holdout_sha256"]="invalid"
        with self.assertRaises(ValueError):
            evaluate(self.report,self.parts)

    def test_incomplete_outputs(self):
        self.report["after"]["generation"]["rows"]=[]
        with self.assertRaises(ValueError):
            evaluate(self.report,self.parts)

    def test_no_editorial_approval(self):
        r=evaluate(self.report,self.parts)
        for key in ("independent_evaluation","facts_verified","training_authorized","production_ready"):
            self.assertFalse(r[key])
