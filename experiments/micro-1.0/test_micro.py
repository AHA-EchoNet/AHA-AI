import importlib.util
import tempfile
import unittest
from pathlib import Path

import torch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("micro",HERE/"train.py")
micro=importlib.util.module_from_spec(spec)
spec.loader.exec_module(micro)
from aha_tokenizer import Tokenizer, PAD, fit
from freeze_corpus import freeze

DEMO=HERE.parents[1]/"knowledge"/"examples"/"demo.jsonl"


class MicroTests(unittest.TestCase):
    def test_windows_do_not_cross_documents(self):
        rows=micro.windows(["a","b"],Tokenizer([]),4)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0][1],[97,258,PAD,PAD])
        self.assertEqual(rows[1][1],[98,258,PAD,PAD])

    def test_every_target_once(self):
        rows=micro.windows(["abcdef"],Tokenizer([]),3)
        self.assertEqual([v for _,y in rows for v in y if v!=PAD],
                         [97,98,99,100,101,102,258])

    def test_causal_attention(self):
        torch.manual_seed(1)
        m=micro.Micro(280).eval()
        x=torch.tensor([[1,2,3,4]])
        y=torch.tensor([[1,2,99,100]])
        with torch.no_grad():
            self.assertTrue(torch.allclose(m(x)[:,:2],m(y)[:,:2],atol=1e-5))

    def test_demo_training_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            corpus=root/"corpus"
            freeze([DEMO],corpus,demo=True)
            tokenizer=root/"tokenizer.json"
            fit(corpus,tokenizer,280,allow_demo=True)
            import shutil
            shutil.rmtree(corpus/"evaluation")
            shutil.rmtree(corpus/"retrieval")
            with self.assertRaises(ValueError):
                micro.train(corpus,tokenizer,root/"denied",steps=1)
            report=micro.train(corpus,tokenizer,root/"run",steps=2,batch_size=2,allow_demo=True)
            self.assertEqual(report["mode"],"demo")
            self.assertTrue(report["causal_mask_test"])
            self.assertTrue(report["checkpoint_reload_test"])
            self.assertGreater(report["tokens_processed"],0)


if __name__=="__main__":
    unittest.main()
