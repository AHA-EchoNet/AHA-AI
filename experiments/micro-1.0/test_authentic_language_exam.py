import unittest
from types import SimpleNamespace
import torch
from aha_tokenizer import Tokenizer
from authentic_language_exam import predict, prompts


class FixedModel:
    def __init__(self, tok, choices, block=1024):
        self.config={"block":block}
        self.labels=[tok.encode(x)[0] for x in ("A","B")]
        self.choices=iter(choices)
        self.calls=0

    def eval(self):
        return self

    def __call__(self,x):
        self.calls+=1
        logits=torch.zeros((1,x.shape[1],max(self.labels)+1))
        choice=next(self.choices)
        if choice is not None:
            logits[0,-1,self.labels[choice]]=1
        return logits


class LanguageModelExamTests(unittest.TestCase):
    def setUp(self):
        self.tok=Tokenizer([])
        self.text="En fiktiv setning."
        self.task=dict(question="Hvilken?", options=["En","To"])

    def test_semantic_choice_in_both_orders(self):
        self.assertEqual(predict(FixedModel(self.tok,[0,1]),self.tok,self.text,self.task),(0,None))
        self.assertEqual(predict(FixedModel(self.tok,[1,0]),self.tok,self.text,self.task),(1,None))

    def test_position_bias_and_ties_abstain(self):
        self.assertEqual(predict(FixedModel(self.tok,[0,0]),self.tok,self.text,self.task),(None,"order_sensitive"))
        self.assertEqual(predict(FixedModel(self.tok,[None]),self.tok,self.text,self.task),(None,"tie"))

    def test_context_overflow_never_truncates(self):
        model=FixedModel(self.tok,[],block=8)
        self.assertEqual(predict(model,self.tok,self.text,self.task),(None,"context_overflow"))
        self.assertEqual(model.calls,0)

    def test_prompt_has_no_answer_key(self):
        task=dict(self.task,correct=1,rationale="PRIVATE RATIONALE")
        p=list(prompts(self.text,task))
        self.assertEqual([order for order,_ in p],[(0,1),(1,0)])
        self.assertIn("A: En",p[0][1])
        self.assertIn("A: To",p[1][1])
        self.assertTrue(all("PRIVATE RATIONALE" not in x[1] for x in p))


if __name__=="__main__":
    unittest.main()
