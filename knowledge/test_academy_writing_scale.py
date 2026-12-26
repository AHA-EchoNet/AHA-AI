import json
import unittest
from academy_writing_scale import FIXTURE, EXPANSION, NEW, assemble, report
from academy_writing_curriculum import validate


class WritingScaleTests(unittest.TestCase):
    def setUp(self):
        self.base=FIXTURE.read_bytes()
        self.expansion=EXPANSION.read_bytes()
        self.raw=NEW.read_bytes()
        self.new=json.loads(self.raw)

    def parts(self):
        return assemble(self.base,self.expansion,self.raw)

    def mutate(self):
        return assemble(self.base,self.expansion,json.dumps(self.new,ensure_ascii=False).encode())

    def test_counts_and_balanced_train(self):
        p=self.parts()
        self.assertEqual({k:len(v) for k,v in p.items()},
                         {"train":64,"examined_holdout":16,"fresh_development":8})
        self.assertEqual(set(report(self.base,self.expansion,self.raw)["by_category"]["train"].values()),{8})

    def test_group_isolation(self):
        p=self.parts()
        groups=[{r["group"] for r in rows} for rows in p.values()]
        self.assertEqual(len(set.union(*groups)),88)
        self.assertEqual(sum(map(len,groups)),88)

    def test_examined_holdout_unchanged(self):
        expected=[r for raw in (self.base,self.expansion) for r in json.loads(raw)["examples"] if r["split"]=="holdout"]
        self.assertEqual(self.parts()["examined_holdout"],expected)

    def test_old_validator_stays_strict(self):
        with self.assertRaises(ValueError):
            validate(self.new)

    def test_expansion_digest_checked(self):
        with self.assertRaises(ValueError):
            assemble(self.base,self.expansion+b"\n",self.raw)

    def test_cross_version_group_rejected(self):
        self.new["examples"][0]["group"]=json.loads(self.base)["examples"][0]["group"]
        with self.assertRaises(ValueError):
            self.mutate()

    def test_cross_version_text_rejected(self):
        self.new["examples"][0]["brief"]=json.loads(self.expansion)["examples"][-1]["brief"]
        with self.assertRaises(ValueError):
            self.mutate()

    def test_no_self_approval(self):
        self.new["examples"][0]["training_approved"]=True
        with self.assertRaises(ValueError):
            self.mutate()

    def test_report_no_training(self):
        r=report(self.base,self.expansion,self.raw)
        self.assertEqual(r["training_approved"],0)
        self.assertFalse(r["training_started"])
        self.assertFalse(r["independent_evaluation"])
