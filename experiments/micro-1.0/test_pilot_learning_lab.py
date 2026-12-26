import copy
import json
from pathlib import Path
import tempfile
import unittest

from pilot_learning_lab import summarize_pair, aggregate, experiment
from pilot_training_plan import config


def report(preset, seed=42, final=4.0):
    return dict(mode="synthetic-only",status="complete",authentic_training_started=False,
                configuration=config(preset=preset,steps=4,batch=2,seed=seed,vocab=280,interval=2),
                dataset_sha256={"train":"a"*64,"validation":"b"*64},
                binding={"tokenizer_sha256":"c"*64},validation_tokens=100,
                planned_steps=4,completed_steps=4,parameters=1000,tokens_processed=200,
                history=[dict(step=0,validation_loss=5.0),dict(step=2,validation_loss=4.5),
                         dict(step=4,validation_loss=final)],checkpoint_sha256="d"*64)


class LearningLabTests(unittest.TestCase):
    def test_pair_summary(self):
        p=summarize_pair(report("small"),report("wide-long",final=3.0))
        self.assertEqual(p["final_nll_difference"],-1.0)
        self.assertEqual(p["models"]["small"]["delta_nll"],-1.0)
        self.assertEqual(p["models"]["wide-long"]["best_step"],4)
        self.assertTrue(p["equal_training_token_budget"])

    def test_reject_incompatible_inputs(self):
        a=report("small")
        for key,value in (("mode","reviewed"),("status","paused"),("validation_tokens",99),
                          ("dataset_sha256",{}),("planned_steps",5),("completed_steps",3)):
            b=report("wide-long")
            b[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                summarize_pair(a,b)
        with self.assertRaises(ValueError):
            summarize_pair(a,report("wide-long",seed=43))
        b=report("wide-long")
        b["binding"]["tokenizer_sha256"]="e"*64
        with self.assertRaises(ValueError):
            summarize_pair(a,b)

    def test_reject_invalid_curve(self):
        a,b=report("small"),report("wide-long")
        b["history"][1]["validation_loss"]=float("nan")
        with self.assertRaises(ValueError):
            summarize_pair(a,b)
        b=report("wide-long")
        b["history"][1]["step"]=1
        with self.assertRaises(ValueError):
            summarize_pair(a,b)

    def test_baseline_can_remain_best(self):
        a,b=report("small"),report("wide-long",final=6.0)
        b["history"][1]["validation_loss"]=5.5
        self.assertEqual(summarize_pair(a,b)["models"]["wide-long"]["best_step"],0)

    def test_token_budget_disclosed(self):
        a,b=report("small"),report("wide-long")
        b["tokens_processed"]+=1
        self.assertFalse(summarize_pair(a,b)["equal_training_token_budget"])

    def test_aggregate_distinct_seeds(self):
        pairs=[dict(seed=i,**summarize_pair(report("small",i),report("wide-long",i,3.0)))
               for i in (42,43)]
        result=aggregate(pairs)
        self.assertEqual(result["mean_paired_final_difference"],-1)
        self.assertEqual(result["wide_lower_final"],2)
        self.assertEqual(result["models"]["wide-long"]["sample_sd"],0)
        self.assertFalse(result["production_ready"])
        with self.assertRaises(ValueError):
            aggregate([pairs[0],pairs[0]])

    def test_budget(self):
        with tempfile.TemporaryDirectory() as td:
            for steps,seeds in ((101,[42]),(4,[42,42]),(4,[])):
                with self.assertRaises(ValueError):
                    experiment(Path(td)/"run",steps,seeds)

    def test_actual_synthetic_paired_training(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"lab"
            result=experiment(root,steps=6,seeds=(42,43,44),interval=2)
            self.assertEqual(result["seeds"],3)
            self.assertEqual(json.loads((root/"comparison.json").read_text()),result)
            self.assertEqual(len(list(root.iterdir())),7)
            self.assertFalse(result["authentic_training_started"])
            for p in result["pairs"]:
                self.assertEqual([r["step"] for r in p["models"]["small"]["history"]],[0,2,4,6])
            print("AHA_LAB_TEST "+json.dumps(result,sort_keys=True),flush=True)
