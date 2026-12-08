import tempfile
import unittest
from pathlib import Path

import torch
from torch import nn

from train import train
from generate import generate, open_model
from aha_tokenizer import Tokenizer, PAD, BOS, EOS, fit
from freeze_corpus import freeze

HERE=Path(__file__).resolve().parent
DEMO=HERE.parents[1]/"knowledge"/"examples"/"demo.jsonl"


class Stub(nn.Module):
    def __init__(self, token):
        super().__init__()
        self.config={"block":8,"vocab":259}
        self.selected=token

    def forward(self,x):
        logits=torch.full((*x.shape,259),-100.0)
        logits[:,:,PAD]=1000
        logits[:,:,BOS]=999
        logits[:,:,self.selected]=100
        return logits


class GenerationTests(unittest.TestCase):
    def test_greedy_ignores_pad_and_bos(self):
        result=generate(Stub(65),Tokenizer([]),"Hei",count=3,temperature=0)
        self.assertEqual(result["continuation"],"AAA")
        self.assertEqual(result["generated_tokens"],3)

    def test_eos(self):
        result=generate(Stub(EOS),Tokenizer([]),"Hei",count=5,temperature=0)
        self.assertEqual(result["stop"],"eos")
        self.assertEqual(result["continuation"],"")

    def test_invalid_utf8_visible(self):
        result=generate(Stub(255),Tokenizer([]),"Hei",count=1,temperature=0)
        self.assertFalse(result["valid_utf8"])
        self.assertEqual(result["continuation"],"\ufffd")

    def test_seeded_sample(self):
        model,tok=Stub(65),Tokenizer([])
        self.assertEqual(generate(model,tok,"Hei",count=2,seed=7),
                         generate(model,tok,"Hei",count=2,seed=7))

    def test_bad_parameters(self):
        for kwargs in ({"count":0},{"temperature":float("nan")},{"top_k":-1}):
            with self.assertRaises(ValueError):
                generate(Stub(65),Tokenizer([]),"Hei",**kwargs)

    def test_checkpoint_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            corpus=root/"corpus"
            freeze([DEMO],corpus,demo=True)
            tok=root/"tok.json"
            fit(corpus,tok,280,allow_demo=True)
            train(corpus,tok,root/"run",steps=2,batch_size=2,allow_demo=True)
            checkpoint=root/"run"/"micro.pt"
            model,tokenizer,meta=open_model(checkpoint,tok)
            self.assertEqual(meta["mode"],"demo")
            sample=generate(model,tokenizer,"Hva er historie?",count=4,temperature=0)
            self.assertLessEqual(sample["generated_tokens"],4)
            with tok.open("a",encoding="utf-8") as f:
                f.write(" ")
            with self.assertRaisesRegex(ValueError,"checksum"):
                open_model(checkpoint,tok)


if __name__=="__main__":
    unittest.main()
