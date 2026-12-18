import unittest
import torch
from academy_content_ranker import Ranker,prompt,encode,evaluate,batch_loss
from aha_tokenizer import learn
from academy_reasoning_data import tasks

class ContentRankerTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(2)
        torch.manual_seed(7)
        self.task=tasks("train")[0]
        self.tok=learn([prompt(self.task,o) for o in self.task["options"]],280)
        self.model=Ranker(self.tok.vocab_size)
    def test_option_prompt_independent(self):
        t=self.task
        p=prompt(t,t["options"][0])
        altered=dict(t,options=list(reversed(t["options"])))
        self.assertEqual(p,prompt(altered,t["options"][0]))
        self.assertNotIn(t["text"],prompt(t,t["options"][0],ablate=True))
    def test_permutation_same_semantic_prediction(self):
        t=self.task
        a=evaluate(self.model,self.tok,[t])["rows"][0]
        order=[2,0,1]
        b=evaluate(self.model,self.tok,[dict(t,options=[t["options"][i] for i in order],
                                                correct=order.index(t["correct"]))])["rows"][0]
        self.assertEqual(a["answer"],None if b["answer"] is None else order[b["answer"]])
        self.assertEqual(a["correct"],b["correct"])
    def test_training_loss_differentiable(self):
        loss=batch_loss(self.model,[encode(self.task,self.tok)])
        self.assertTrue(torch.isfinite(loss))
        loss.backward()
        self.assertIsNotNone(self.model.head.weight.grad)
    def test_reject_duplicate_alternative(self):
        with self.assertRaises(ValueError):
            encode(dict(self.task,options=["same","same"]),self.tok)

if __name__=="__main__":
    unittest.main()
