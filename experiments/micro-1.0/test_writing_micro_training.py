import unittest
import torch
from writing_micro_training import (FIXTURE,EXPANSION,combine,tokenizer_for,
                                    encode,prompt,batch,BOS,EOS,PAD,run)


class WritingMicroTests(unittest.TestCase):
    def test_target_boundary(self):
        parts=combine(FIXTURE.read_bytes(),EXPANSION.read_bytes())
        tok=tokenizer_for(parts["train"])
        row=parts["train"][0]
        x,y=encode(row,tok)
        prefix=[BOS]+tok.encode(prompt(row))
        self.assertEqual(x[:len(prefix)],prefix)
        self.assertEqual(y[:len(prefix)-1],[PAD]*(len(prefix)-1))
        self.assertEqual(y[len(prefix)-1:],tok.encode(" "+row["after"])+[EOS])
        self.assertEqual(len(x),len(y))

    def test_batch_only_pads(self):
        x,y=batch([([1,2],[2,3]),([1],[3])])
        self.assertEqual(x.tolist(),[[1,2],[1,PAD]])
        self.assertEqual(y.tolist(),[[2,3],[3,PAD]])

    def test_single_step_updates_model_and_retains_holdout(self):
        report,model,tok=run(seed=42,steps=1)
        self.assertGreater(report["changed_state_tensors"],0)
        self.assertGreater(report["target_tokens_processed"],0)
        self.assertEqual(report["train_examples"],32)
        self.assertEqual(report["holdout_examples"],16)
        self.assertEqual(report["before"]["generation"]["count"],16)
        self.assertEqual(report["after"]["generation"]["count"],16)
        self.assertFalse(report["independent_evaluation"])
        self.assertFalse(report["production_ready"])


if __name__=="__main__":
    unittest.main()
