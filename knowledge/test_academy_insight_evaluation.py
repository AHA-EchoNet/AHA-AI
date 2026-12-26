import copy
import json
import unittest
import academy_insight_evaluation as api
import academy_dialectical_exam as exam
import academy_synthesis as synthesis
import test_academy_synthesis as fixtures

class InsightEvaluationTests(unittest.TestCase):
    def setUp(self):
        f=fixtures.SynthesisTests()
        f.setUp()
        self.state,self.sheet,self.event=f.state,f.sheet,f.event
        self.c=f.context()
    def proposal(self,text=None):
        if text is None:
            return synthesis.propose(self.state,self.event["id"],self.sheet)
        def generator(c):
            d=synthesis.baseline(c)
            d["synthesis"]=text
            return d
        return synthesis.propose(self.state,self.event["id"],self.sheet,generator=generator,allow_model=True)
    def evaluate(self,ps):
        return api.evaluate(self.state,self.event["id"],self.sheet,ps)
    def test_normalized_repetition(self):
        self.assertEqual(api.compare_text("Ære, og plikt.","ÆRE og plikt!")["signal"],"normalized_repetition")
    def test_polarity_is_not_proof(self):
        r=api.compare_text("Dannelse krever kunnskap.","Dannelse krever ikke kunnskap.")
        self.assertEqual(r["signal"],"possible_polarity_difference")
        self.assertFalse(r["contradiction_verified"])
    def test_lexical_overlap_not_novelty(self):
        r=api.compare_text("Kunnskap gir dannelse.","Dannelse og kunnskap gir forståelse.")
        self.assertGreater(r["overlap"],0.5)
        self.assertFalse(r["novelty_verified"])
        self.assertFalse(r["semantic_equivalence_verified"])
    def test_repetition_against_history(self):
        p=self.proposal(self.c["priors"][0]["text"])
        r=self.evaluate([p])
        self.assertEqual(r["proposals"][0]["disposition"],"repetition_review")
        self.assertTrue(r["proposals"][0]["duplicate_text_detected"])
    def test_pairwise_comparison(self):
        ps=[self.proposal(),self.proposal("Et nytt perspektiv til vurdering."),
            self.proposal("En annen mulig forklaring.")]
        r=self.evaluate(ps)
        self.assertEqual(len(r["pairs"]),3)
        self.assertEqual(api.summary(r)["prior_comparisons"],3)
        self.assertIsNone(r["winner"])
    def test_duplicate_identity(self):
        p=self.proposal()
        with self.assertRaises(ValueError): self.evaluate([p,p])
    def test_bounds(self):
        for p in ([],[self.proposal()]*7):
            with self.assertRaises(ValueError): self.evaluate(p)
    def test_modified_proposal(self):
        p=self.proposal()
        p["draft"]["synthesis"]="Altered"
        with self.assertRaises(ValueError): self.evaluate([p])
    def test_rehashed_invalid_source(self):
        from pilot_rights_registry import fingerprint
        p=self.proposal()
        p["draft"]["incoming_spans"][0]["quote"]="fabricated"
        p["proposal_sha256"]=fingerprint({k:v for k,v in p.items() if k!="proposal_sha256"})
        with self.assertRaises(ValueError): self.evaluate([p])
    def test_wrong_context(self):
        p=self.proposal()
        p["context_sha256"]="0"*64
        with self.assertRaises(ValueError): self.evaluate([p])
    def test_summary_privacy_and_no_mutation(self):
        before=copy.deepcopy(self.state)
        r=self.evaluate([self.proposal()])
        self.assertEqual(before,self.state)
        self.assertNotIn(self.event["text"],json.dumps(api.summary(r)))
        self.assertFalse(r["canonical_write"])
    def test_dialectical_exam(self):
        b=exam.build()
        self.assertEqual(len(b["prompts"]),12)
        self.assertTrue(all("correct_index" not in p for p in b["prompts"]))
        r=exam.grade({k:v["correct_index"] for k,v in b["answer_key"].items()})
        self.assertEqual(r["correct"],12)
        self.assertFalse(r["model_evaluation"])
        self.assertEqual(exam.grade({"repeat":0})["correct"],0)
    def test_invalid_exam_response(self):
        for r in ({"unknown":0},{"repeat":True},{"repeat":3},[]):
            with self.assertRaises(ValueError): exam.grade(r)

if __name__=="__main__":
    unittest.main()
