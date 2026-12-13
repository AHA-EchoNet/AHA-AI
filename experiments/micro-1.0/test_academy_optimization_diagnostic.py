import unittest
import torch
from academy_optimization_diagnostic import paired_loss,metrics,flatten
from academy_extended_training import ContextEncoder
from academy_extended_pairs import pairs
from academy_content_ranker import prompt,encode
from aha_tokenizer import learn

class OptimizationDiagnosticTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(2)
        torch.manual_seed(7)
        self.ps=pairs("train")[:2]
        self.tok=learn([prompt(t,o) for t in flatten(self.ps) for o in t["options"]],280)
        self.model=ContextEncoder(self.tok.vocab_size,width=32)
        self.examples=[encode(t,self.tok) for t in flatten(self.ps)]
    def test_paired_loss_gradients(self):
        a=paired_loss(self.model,self.examples)
        b=paired_loss(self.model,self.examples,.25)
        self.assertGreaterEqual(float(b),float(a))
        b.backward()
        self.assertTrue(torch.isfinite(b))
        self.assertIsNotNone(self.model.token.weight.grad)
    def test_incomplete_pair_rejected(self):
        with self.assertRaises(ValueError):
            paired_loss(self.model,self.examples[:1])
    def test_metrics(self):
        r=metrics(self.model,self.tok,self.ps)
        self.assertEqual(r["tasks"],4)
        self.assertEqual(r["pairs"],2)
        self.assertLessEqual(r["both_correct"],2)

if __name__=="__main__":
    unittest.main()
