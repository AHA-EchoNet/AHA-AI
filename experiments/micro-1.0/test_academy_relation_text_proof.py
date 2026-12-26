import unittest
from copy import deepcopy
from academy_relation_text_experiment import parser_report,challenge
from academy_relation_text_proof import parse_passage,solve,verify,gate
from academy_relation_curriculum import pairs,flatten,RULES,OPTIONS,question

class TextProofTests(unittest.TestCase):
    def test_all_rendered_splits(self):
        for split,count in (("train",144),("validation",48),("test",72)):
            r=parser_report(pairs(split))
            self.assertEqual(r["correct"],count)
            self.assertEqual(r["proofs"],count//2)
            self.assertEqual(r["abstained"],0)
    def test_unsupported_text_and_direction(self):
        r=challenge()
        self.assertEqual(r["correct"],8)
    def test_receipt_exact_spans(self):
        t=flatten(pairs("test"))[0]
        r=solve(t["text"],t["question"],t["options"])
        self.assertEqual(len(r["evidence"]),2)
        for e in r["evidence"]:
            self.assertEqual(t["text"][e["start"]:e["end"]],e["quote"])
        self.assertTrue(verify(t["text"],t["question"],t["options"],r))
    def test_tampered_receipt_rejected(self):
        t=flatten(pairs("test"))[0]
        r=solve(t["text"],t["question"],t["options"])
        r["evidence"][0]["quote"]="invented"
        with self.assertRaises(ValueError):
            verify(t["text"],t["question"],t["options"],r)
    def test_gate_abstains_on_neural_disagreement(self):
        t=flatten(pairs("test"))[0]
        r=gate(t["text"],t["question"],t["options"],1-t["correct"])
        self.assertIsNone(r["answer"])
        self.assertEqual(r["status"],"neural_disagreement")
        self.assertEqual(gate(t["text"],t["question"],t["options"],t["correct"])["answer"],t["correct"])
    def test_no_entailment_is_not_world_falsehood(self):
        t=flatten(pairs("test"))[1]
        r=solve(t["text"],t["question"],t["options"])
        self.assertEqual(r["status"],"not_entailed")
        self.assertFalse(r["world_truth_verified"])
        self.assertEqual(r["evidence"],[])
    def test_no_hidden_structured_metadata(self):
        t=flatten(pairs("test"))[0]
        altered=deepcopy(t)
        altered["facts"]=[]
        altered["query"]=("related","bad","wrong")
        self.assertEqual(solve(t["text"],t["question"],t["options"]),
                         solve(altered["text"],altered["question"],altered["options"]))
    def test_full_sentence_consumption(self):
        with self.assertRaises(ValueError):
            parse_passage("nav er en underkategori av tel.tel er beslektet med nav.")
        with self.assertRaises(ValueError):
            parse_passage("nav er en underkategori av nav.")
    def test_invalid_neural_candidate(self):
        t=flatten(pairs("test"))[0]
        with self.assertRaises(ValueError):
            gate(t["text"],t["question"],t["options"],True)

if __name__=="__main__":
    unittest.main()
