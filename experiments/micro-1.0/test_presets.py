import tempfile
import unittest
from pathlib import Path

import torch
from train import Micro, PRESETS, train
from aha_tokenizer import fit
from freeze_corpus import freeze
from generate import open_model

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


class PresetTests(unittest.TestCase):
    def test_model_sizes(self):
        models={name: Micro(512, **config) for name,config in PRESETS.items()}
        counts={k:sum(p.numel() for p in m.parameters()) for k,m in models.items()}
        self.assertGreater(counts["wide"],counts["small"])
        self.assertGreater(counts["wide-long"],counts["wide"])
        self.assertEqual(models["wide"].config["block"],64)
        self.assertEqual(models["wide-long"].config["block"],128)

    def test_long_forward_and_causality(self):
        m=Micro(280, **PRESETS["wide-long"]).eval()
        x=torch.ones((1,128),dtype=torch.long)
        y=x.clone(); y[:,64:]=2
        with torch.no_grad():
            self.assertEqual(tuple(m(x).shape),(1,128,280))
            self.assertTrue(torch.allclose(m(x)[:,:64],m(y)[:,:64],atol=1e-5,rtol=1e-5))

    def test_unknown_preset(self):
        with self.assertRaisesRegex(ValueError,"preset"):
            train(None,None,None,preset="unknown")

    def test_wide_checkpoint_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            freeze([DEMO],root/"corpus",demo=True)
            fit(root/"corpus",root/"tok.json",280,allow_demo=True)
            result=train(root/"corpus",root/"tok.json",root/"run",steps=1,batch_size=2,allow_demo=True,preset="wide")
            self.assertEqual(result["preset"],"wide")
            model,_,_=open_model(root/"run"/"micro-best.pt",root/"tok.json")
            self.assertEqual(model.config["width"],128)


if __name__=="__main__":
    unittest.main()
