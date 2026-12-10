import unittest
import torch
from train import Micro
from dialectical_finetune import load_cases
from dialectical_readout import Readout,batch,metrics,rows_for,shuffled_labels,text_for

class FakeTokenizer:
    def encode(self,s):
        return list(s.encode())

class ReadoutTests(unittest.TestCase):
    def test_features_preserve_existing_language_head(self):
        torch.manual_seed(1)
        model=Micro(32,block=16,width=16,heads=4,layers=1).eval()
        ids=torch.tensor([[1,2,3]])
        self.assertTrue(torch.equal(model(ids),model.output(model.features(ids))))
    def test_padding_cannot_change_readout(self):
        torch.manual_seed(2)
        model=Readout(Micro(32,block=16,width=16,heads=4,layers=1)).eval()
        a=model(torch.tensor([[1,2,3]]),torch.tensor([3]))
        b=model(torch.tensor([[1,2,3,4,5]]),torch.tensor([3]))
        self.assertTrue(torch.allclose(a,b,atol=1e-5,rtol=1e-5))
    def test_input_ablation_does_not_include_prior_or_labels(self):
        case=load_cases()[0][0]
        full=text_for(case)
        incoming=text_for(case,True)
        self.assertIn(case["prior"]["claim"],full)
        self.assertNotIn(case["prior"]["claim"],incoming)
        self.assertIn(case["incoming"]["claim"],incoming)
        self.assertNotIn("Svar (A/B)",full)
        self.assertEqual(full.split("Nytt materiale:")[1],incoming.split("Nytt materiale:")[1])
    def test_no_truncation(self):
        with self.assertRaisesRegex(ValueError,"No truncation"):
            rows_for(load_cases()[0],FakeTokenizer(),8,"pair")
    def test_shuffled_labels_are_balanced_reproducible_and_half_changed(self):
        rows=[(str(i),[i],i%2) for i in range(16)]
        other=shuffled_labels(rows,42)
        self.assertEqual(other,shuffled_labels(rows,42))
        self.assertEqual(sum(r[2] for r in other),8)
        self.assertEqual(sum(a[2]!=b[2] for a,b in zip(rows,other)),8)
        self.assertEqual([r[:2] for r in rows],[r[:2] for r in other])
    def test_unanswered_and_constant_baseline(self):
        rows=[("yes",[1],1),("no",[2],0)]
        self.assertEqual(metrics(rows,[1,1])["balanced_accuracy"],0.5)
        self.assertEqual(metrics(rows,[None,0])["balanced_accuracy"],0.5)
        self.assertEqual(metrics(rows,[None,0])["unanswered"],1)
        self.assertEqual(metrics(rows,[1,0])["balanced_accuracy"],1)
    def test_learning_gradient_reaches_micro(self):
        model=Readout(Micro(32,block=16,width=16,heads=4,layers=1))
        x,length,y=batch([("yes",[1,2,3],1),("no",[4,5],0)])
        torch.nn.functional.cross_entropy(model(x,length),y).backward()
        self.assertGreater(float(model.micro.token.weight.grad.abs().sum()),0)

if __name__=="__main__":
    unittest.main()
