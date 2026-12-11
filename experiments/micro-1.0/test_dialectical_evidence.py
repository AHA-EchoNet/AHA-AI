import unittest
from dialectical_finetune import load_cases
from dialectical_readout import crossed_cases,CROSSED_TRAINING,rows_for,metrics,ARMS
from dialectical_evidence import evidence_cases,claims_only,evidence_metrics

class Tokenizer:
    def encode(self,text):
        return list(text.encode())

class EvidenceTests(unittest.TestCase):
    def fixture(self):
        existing=load_cases()
        held=crossed_cases(existing)
        matched=crossed_cases([*existing,held],CROSSED_TRAINING)
        return [*existing,held,matched]
    def test_disjoint_balanced_evidence_pairs(self):
        existing=self.fixture()
        cases=evidence_cases(existing)
        self.assertEqual(len(cases),16)
        self.assertEqual(sum(c["worth_review"] for c in cases),8)
        for a,b in zip(cases[::2],cases[1::2]):
            self.assertEqual(a["prior"],b["prior"])
            self.assertEqual(a["incoming"]["claim"],b["incoming"]["claim"])
            self.assertNotEqual(a["incoming"]["sentences"],b["incoming"]["sentences"])
            self.assertEqual([a["worth_review"],b["worth_review"]],[True,False])
        with self.assertRaisesRegex(ValueError,"Repeated claim"):
            evidence_cases([*existing,cases])
    def test_claim_ablation_is_identical_under_all_architectures(self):
        cases=evidence_cases(self.fixture())
        for arm in ARMS:
            full=rows_for(cases,Tokenizer(),2048,arm)
            claims=rows_for(claims_only(cases),Tokenizer(),2048,arm)
            for a,b,c,d in zip(full[::2],full[1::2],claims[::2],claims[1::2]):
                if arm=="pair_evidence_claims":
                    self.assertEqual(a[1],b[1])
                else:
                    self.assertNotEqual(a[1],b[1])
                self.assertEqual(c[1],d[1])
                self.assertNotEqual(c[2],d[2])
    def test_constant_and_perfect_metrics(self):
        rows=[("x:support",[1],1),("x:insufficient",[2],0)]
        self.assertEqual(evidence_metrics(metrics(rows,[1,1]))["both_correct"],0)
        self.assertEqual(evidence_metrics(metrics(rows,[1,1]))["unchanged_answer"],1)
        self.assertEqual(evidence_metrics(metrics(rows,[1,0]))["correct_direction_changes"],1)
        self.assertEqual(evidence_metrics(metrics(rows,[None,0]))["both_correct"],0)
        with self.assertRaisesRegex(ValueError,"Incomplete evidence pair"):
            evidence_metrics({"predictions":[{"id":"x:support","expected":1,"prediction":1}]})
    def test_no_labels_in_model_input(self):
        cases=evidence_cases(self.fixture())
        for arm in ARMS:
            before=rows_for(cases,Tokenizer(),2048,arm)
            changed=rows_for([{**c,"id":"different","worth_review":not c["worth_review"]} for c in cases],Tokenizer(),2048,arm)
            self.assertEqual([r[1] for r in before],[r[1] for r in changed])
if __name__=="__main__":
    unittest.main()
