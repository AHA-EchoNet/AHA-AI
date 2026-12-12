import unittest
import torch
from train import Micro
from aha_tokenizer import FIRST_MERGE, PAD, BOS
from dialectical_finetune import load_cases
from dialectical_readout import Readout,batch,metrics,rows_for,shuffled_labels,text_for,crossed_cases,crossed_metrics,CROSSED_TRAINING,InteractionReadout,split_pair_batch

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
        model=Readout(Micro(FIRST_MERGE,block=16,width=16,heads=4,layers=1))
        x,length,y=batch([("yes",[1,2,3],1),("no",[4,5],0)])
        self.assertEqual(int(x[1,-1]),PAD)
        torch.nn.functional.cross_entropy(model(x,length),y).backward()
        self.assertGreater(float(model.micro.token.weight.grad.abs().sum()),0)

    def test_crossed_groups_have_same_input_with_opposite_labels(self):
        cases=crossed_cases(load_cases())
        self.assertEqual(len(cases),24)
        for i in range(0,len(cases),4):
            a,b,c,d=cases[i:i+4]
            self.assertEqual(text_for(a,True),text_for(c,True))
            self.assertEqual(text_for(b,True),text_for(d,True))
            self.assertEqual(a["prior"],b["prior"])
            self.assertEqual(c["prior"],d["prior"])
            self.assertEqual([r["worth_review"] for r in (a,b,c,d)],[False,True,True,False])
    def test_matched_training_is_disjoint_from_all_evaluation_claims(self):
        existing=load_cases()
        heldout=crossed_cases(existing)
        train=crossed_cases([*existing,heldout],CROSSED_TRAINING)
        self.assertEqual(len(train),24)
        self.assertEqual(sum(r["worth_review"] for r in train),12)
        self.assertTrue({r["id"] for r in train}.isdisjoint(r["id"] for r in heldout))
        rows=rows_for(train,FakeTokenizer(),2048,"incoming_matched")
        for i in range(0,len(rows),4):
            self.assertEqual(rows[i][1],rows[i+2][1])
            self.assertNotEqual(rows[i][2],rows[i+2][2])
            self.assertEqual(rows[i+1][1],rows[i+3][1])
            self.assertNotEqual(rows[i+1][2],rows[i+3][2])
        with self.assertRaisesRegex(ValueError,"Repeated claim"):
            crossed_cases([*existing,train],CROSSED_TRAINING)
    def test_interaction_encoding_preserves_direction_and_both_sides(self):
        case=load_cases()[0][0]
        row=rows_for([case],FakeTokenizer(),2048,"interaction")[0]
        ids,ln,_=batch([row])
        (left,ll),(right,rl)=split_pair_batch(ids,ln)
        self.assertEqual(int(ll[0]+rl[0]),len(row[1]))
        self.assertEqual(bytes(left[0,1:].tolist()).decode().split("Påstand: ")[1],case["prior"]["claim"])
        self.assertEqual(bytes(right[0,1:].tolist()).decode().split("Påstand: ")[1],case["incoming"]["claim"])
        swapped={**case,"prior":case["incoming"],"incoming":case["prior"]}
        self.assertNotEqual(rows_for([swapped],FakeTokenizer(),2048,"interaction")[0][1],row[1])
        with self.assertRaisesRegex(ValueError,"No truncation"):
            rows_for([case],FakeTokenizer(),8,"interaction")

    def test_interaction_padding_and_gradient(self):
        torch.manual_seed(4)
        model=InteractionReadout(Micro(FIRST_MERGE,block=16,width=16,heads=4,layers=1)).eval()
        rows=[("one",[BOS,1,2,BOS,3],1),("two",[BOS,4,BOS,5,6,7],0)]
        x,length,y=batch(rows)
        one,l1,_=batch(rows[:1])
        self.assertTrue(torch.allclose(model(x,length)[0],model(one,l1)[0],atol=1e-5,rtol=1e-5))
        torch.nn.functional.cross_entropy(model(x,length),y).backward()
        for token in (1,3,4,5):
            self.assertGreater(float(model.micro.token.weight.grad[token].abs().sum()),0)
        with self.assertRaisesRegex(ValueError,"two nonempty sides"):
            split_pair_batch(torch.tensor([[BOS,1,2]]),torch.tensor([3]))

    def test_interaction_direction_is_not_hardcoded_symmetric(self):
        torch.manual_seed(7)
        model=InteractionReadout(Micro(FIRST_MERGE,block=16,width=16,heads=4,layers=1)).eval()
        x,length,_=batch([("ab",[BOS,1,BOS,2],1),("ba",[BOS,2,BOS,1],0)])
        self.assertFalse(torch.allclose(model(x,length)[0],model(x,length)[1]))

    def test_same_incoming_shortcut_cannot_pass_group(self):
        rows=[("g:0:0",[1],0),("g:0:1",[2],1),("g:1:0",[1],1),("g:1:1",[2],0)]
        baseline=crossed_metrics(metrics(rows,[0,1,0,1]))
        self.assertEqual(baseline["balanced_accuracy"],.5)
        self.assertEqual(baseline["both_priors_correct"],0)
        self.assertEqual(baseline["all_four_correct"],0)
        ideal=crossed_metrics(metrics(rows,[0,1,1,0]))
        self.assertEqual(ideal["both_priors_correct"],2)
        self.assertEqual(ideal["all_four_correct"],1)

if __name__=="__main__":
    unittest.main()
