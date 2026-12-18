import unittest
from academy_extended_training import ContextEncoder
from academy_extended_pairs import audit,pairs,tasks
from academy_content_ranker import prompt,encode,batch_loss,evaluate
from aha_tokenizer import learn
import torch

class ExtendedContextTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual([audit()[s]["pairs"] for s in ("train","validation","test")],[54,14,28])
    def test_contrast_pair_control(self):
        for p in pairs("test"):
            a,b=p["tasks"]
            self.assertNotEqual(a["correct"],b["correct"])
            for o in a["options"]:
                self.assertEqual(prompt(a,o,ablate=True),prompt(b,o,ablate=True))
    def test_encoder_gradients_and_padding(self):
        torch.set_num_threads(2)
        t=tasks("train")[0]
        tok=learn([prompt(t,o) for o in t["options"]],280)
        m=ContextEncoder(tok.vocab_size,width=32)
        opts,_=encode(t,tok)
        x=torch.tensor([opts[0]])
        m.eval()
        a=m(x,torch.tensor([len(opts[0])-1]))
        from aha_tokenizer import PAD
        b=m(torch.cat([x,torch.full((1,5),PAD)],1),torch.tensor([len(opts[0])-1]))
        torch.testing.assert_close(a,b,atol=1e-5,rtol=1e-5)
        loss=batch_loss(m,[encode(t,tok)])
        loss.backward()
        self.assertTrue(torch.isfinite(loss))
        self.assertIsNotNone(m.token.weight.grad)

if __name__=="__main__":
    unittest.main()
