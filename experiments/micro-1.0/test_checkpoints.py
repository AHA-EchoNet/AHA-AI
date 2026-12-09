import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import torch
import train
from aha_tokenizer import fit
from freeze_corpus import freeze
from generate import open_model

DEMO = Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


class CheckpointTests(unittest.TestCase):
    def test_best_checkpoint_is_selected_on_validation_and_preserves_earlier_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            corpus, tok = root/"corpus", root/"tok.json"
            freeze([DEMO], corpus, demo=True)
            fit(corpus, tok, 280, allow_demo=True)
            shutil.rmtree(corpus/"evaluation")
            shutil.rmtree(corpus/"retrieval")
            with patch.object(train, "evaluate", side_effect=[(9.0,22),(5.0,22),(5.0,22),(6.0,22)]):
                report = train.train(corpus, tok, root/"run", steps=3, batch_size=2,
                                     allow_demo=True, validation_interval=1)
            self.assertEqual(report["best_validation_step"],1)
            self.assertEqual(report["best_validation_loss"],5.0)
            self.assertEqual(report["final_validation_loss"],6.0)
            best_file, final_file = root/"run"/"micro-best.pt", root/"run"/"micro.pt"
            self.assertEqual(report["best_checkpoint_sha256"],hashlib.sha256(best_file.read_bytes()).hexdigest())
            best, _, _ = open_model(best_file, tok)
            final, _, _ = open_model(final_file, tok)
            self.assertTrue(any(not torch.equal(a,b) for a,b in zip(best.parameters(),final.parameters())))
            # An independent run stopped at step 1 must recover the same tensors.
            train.train(corpus, tok, root/"step-one", steps=1, batch_size=2, allow_demo=True)
            one, _, _ = open_model(root/"step-one"/"micro.pt", tok)
            self.assertTrue(all(torch.equal(a,b) for a,b in zip(best.parameters(),one.parameters())))

    def test_validation_interval_must_be_positive_integer(self):
        for value in (True,0,-1,0.5):
            with self.assertRaisesRegex(ValueError,"validation interval"):
                train.train(None,None,None,validation_interval=value)
