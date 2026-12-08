import unittest
from scaling_experiment import compare,PRESETS,SEEDS,STEPS
from answer_grammar import SCALE_PRESETS


def fixture():
    return [{"format":"aha-scale-v1","mode":"demo","preset":p,"seed":s,
             "steps":STEPS,"batch_size":8,"selection":"validation_answer_loss_only",
             "config":{**SCALE_PRESETS[p],"vocab":512},"parameters":1 if p=="scale-base" else 2,
             "corpus_id":"demo","tokenizer_sha256":"same","supervised_tokens":100,
             "best":{"answer_validation_loss":1.0},
             **{split:{"split":split,"questions":180,"correct":90,
                        "skills":{"synthetic":{"questions":180}}}
                for split in ("validation","test")}}
            for p in PRESETS for s in SEEDS]


class ScalingTests(unittest.TestCase):
    def test_four_fixed_arms(self):
        r=compare(fixture())
        self.assertEqual(len(r["arms"]),4)
        self.assertFalse(r["default_model_changed"])
        self.assertFalse(r["production_ready"])

    def test_protocol_mismatch(self):
        for key,value in [("supervised_tokens",99),("seed",100),("corpus_id","other"),
                          ("tokenizer_sha256","different"),("selection","test_score")]:
            rows=fixture();rows[0][key]=value
            with self.assertRaises(ValueError):
                compare(rows)

    def test_missing_arm_and_wrong_context(self):
        rows=fixture()
        with self.assertRaises(ValueError):
            compare(rows[:3])
        rows[0]["config"]["block"]=128
        with self.assertRaises(ValueError):
            compare(rows)
