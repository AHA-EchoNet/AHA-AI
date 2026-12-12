import unittest
from dialectical_probe import probe, prompt_for

CASE = {"id": "demo", "worth_review": True,
        "prior": {"claim": "Første påstand.", "sentences": ["Første observasjon."]},
        "incoming": {"claim": "Andre påstand.", "sentences": ["Andre observasjon."]}}


class DialecticalProbeTest(unittest.TestCase):
    def test_no_labels_and_flip(self):
        self.assertNotIn("worth_review", prompt_for(CASE, False, True))
        self.assertIn("A=Ja, B=Nei", prompt_for(CASE, False, False))
        self.assertIn("A=Nei, B=Ja", prompt_for(CASE, True, False))
        result = probe([CASE], lambda p: {"continuation": "A" if "A=Ja" in p else "B",
                                           "valid_utf8": True}, lambda p: 10, 32)
        self.assertEqual(result["summaries"]["source_aware"]["cases_correct_both_mappings"], 1)

    def test_always_a_does_not_pass_both_mappings(self):
        result = probe([CASE], lambda p: {"continuation": "A", "valid_utf8": True},
                       lambda p: 10, 32)
        self.assertEqual(result["summaries"]["claim_only"]["correct"], 1)
        self.assertEqual(result["summaries"]["claim_only"]["cases_correct_both_mappings"], 0)

    def test_context_limit_prevents_inference(self):
        def fail(p):
            raise AssertionError("Model must not be called")
        result = probe([CASE], fail, lambda p: 30, 32)
        self.assertEqual(result["summaries"]["source_aware"]["fit"], 0)
        self.assertIsNone(result["summaries"]["claim_only"]["accuracy_answered"])

    def test_invalid_output_is_not_answer(self):
        result = probe([CASE], lambda p: {"continuation": "AB", "valid_utf8": True},
                       lambda p: 10, 32)
        self.assertEqual(result["summaries"]["source_aware"]["answered"], 0)
        self.assertFalse(result["semantic_synthesis_verified"])


if __name__ == "__main__":
    unittest.main()
