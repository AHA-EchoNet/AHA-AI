import unittest
from unittest.mock import patch
import torch
from writing_scale_training import inventory,fit_arm,run,tokenizer_for,state_digest,Micro


class WritingScaleTrainingTests(unittest.TestCase):
    def test_inventory_preserves_splits(self):
        small,large,fresh,examined=inventory()
        self.assertEqual((len(small),len(large),len(fresh),len(examined)),(32,64,8,16))
        self.assertEqual(small,large[:32])
        self.assertFalse({r["group"] for r in large}&{r["group"] for r in fresh+examined})

    def test_digest_without_numpy(self):
        model=Micro(259,block=8,width=8,heads=2,layers=1)
        with patch.object(torch.Tensor,"numpy",side_effect=RuntimeError("no NumPy")):
            before=state_digest(model)
            self.assertEqual(before,state_digest(model))
            with torch.no_grad():
                next(model.parameters()).view(-1)[0].add_(1)
            self.assertNotEqual(before,state_digest(model))

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            run(42,0)

    def test_matched_one_step(self):
        report,models,tok=run(42,1)
        a,b=(report["arms"][k] for k in ("base32","expanded64"))
        self.assertEqual(a["initial_sha256"],b["initial_sha256"])
        self.assertNotEqual(a["initial_sha256"],a["final_sha256"])
        self.assertNotEqual(b["initial_sha256"],b["final_sha256"])
        self.assertEqual(a["fresh"]["generation"]["count"],8)
        self.assertEqual(b["fresh"]["generation"]["count"],8)
        self.assertEqual(a["examined"]["generation"]["count"],16)
        self.assertEqual(b["examined"]["generation"]["count"],16)
        self.assertEqual(report["copy_control"]["count"],8)
        self.assertEqual(report["samples_per_arm"],4)
        self.assertFalse(report["independent_evaluation"])
        self.assertFalse(report["production_ready"])


if __name__=="__main__":
    unittest.main()
