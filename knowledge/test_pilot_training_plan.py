import copy
import json
from pathlib import Path
import tempfile
import unittest

from aha_tokenizer import learn, Tokenizer
from pilot_training_plan import config, plan_from_verified_files, prepare, tokenizer_payload
from pilot_quality_audit import digest
from pilot_corpus_package import write_package
from test_pilot_corpus_package import PilotPackageTests, TODAY


def fixtures(train=100, validation=20):
    manifest={"format":"aha-private-writing-pilot-v1","production_ready":False}
    files={"manifest.json":json.dumps(manifest)}
    for split,n,groups in (("train",train,10),("validation",validation,3)):
        rows=[dict(id=split+str(i), group_id=split+str(i%groups), split=split,
                   kind="writing",language="nb",text="Fiktiv norsk øvelse." if split=="train"
                   else "ZZZZZZZZZZ øvelse med blåbær.") for i in range(n)]
        files[split+".jsonl"]="".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows)
    return manifest,files


class TrainingPlanTests(unittest.TestCase):
    def test_settings_bounds(self):
        for kwargs in ({"steps":0},{"batch":9},{"vocab":1025},{"seed":-1},
                       {"interval":0},{"steps":True},{"preset":"academy-3"}):
            with self.assertRaises(ValueError):
                config(**kwargs)

    def test_config_immutability(self):
        a=config()
        a["architecture"]["block"]=9
        self.assertEqual(config()["architecture"]["block"],128)

    def test_thresholds(self):
        m,f=fixtures(99,19)
        plan,tok=plan_from_verified_files(m,f,config())
        self.assertEqual(set(plan["blockers"]),{"train_records_below_minimum",
                                               "validation_records_below_minimum"})
        self.assertIsNone(tok)
        self.assertFalse(plan["training_started"])

    def test_group_threshold(self):
        m,f=fixtures()
        for split in ("train","validation"):
            rs=[json.loads(x) for x in f[split+".jsonl"].splitlines()]
            for r in rs:
                r["group_id"]="one"
            f[split+".jsonl"]="".join(json.dumps(r)+"\n" for r in rs)
        plan,tok=plan_from_verified_files(m,f,config())
        self.assertEqual(set(plan["blockers"]),{"train_groups_below_minimum",
                                               "validation_groups_below_minimum"})
        self.assertIsNone(tok)

    def test_train_only_tokenizer(self):
        m,f=fixtures()
        plan,tok=plan_from_verified_files(m,f,config(vocab=280))
        expected=learn(["Fiktiv norsk øvelse."]*100,280)
        self.assertEqual(tok["merges"],expected.merges)
        self.assertTrue(plan["pilot_data_thresholds_met"])
        self.assertFalse(plan["authentic_training_authorized"])
        self.assertFalse(plan["independent_evaluation_approved"])
        self.assertEqual(plan["tokenizer_sha256"],digest(tokenizer_payload(tok)))

    def test_validation_changes_do_not_change_tokenizer(self):
        m,f=fixtures()
        _,a=plan_from_verified_files(m,f,config(vocab=280))
        f["validation.jsonl"]=f["validation.jsonl"].replace("ZZZZZZZZZZ","ABCDEFGH")
        _,b=plan_from_verified_files(m,f,config(vocab=280))
        self.assertEqual(a,b)

    def test_target_tokens_include_eos(self):
        m,f=fixtures()
        plan,tok=plan_from_verified_files(m,f,config(vocab=259))
        t=Tokenizer(tok["merges"])
        self.assertEqual(plan["splits"]["train"]["target_tokens"],
                         100*(len(t.encode("Fiktiv norsk øvelse."))+1))
        self.assertEqual(plan["splits"]["train"]["windows"],100)

    def test_changed_config_rejected(self):
        m,f=fixtures()
        s=config()
        s["learning_rate"]=1
        with self.assertRaises(ValueError):
            plan_from_verified_files(m,f,s)

    def test_wrong_package_rejected(self):
        m,f=fixtures()
        m["format"]="aha-corpus-v1"
        with self.assertRaises(ValueError):
            plan_from_verified_files(m,f,config())

    def test_no_passages_in_plan(self):
        m,f=fixtures()
        plan,_=plan_from_verified_files(m,f,config(vocab=259))
        self.assertNotIn("Fiktiv norsk",json.dumps(plan))
        self.assertFalse(plan["production_ready"])

    def test_evidence_replay_small_package_blocks_training(self):
        # Reuse the synthetic rights/quality package fixture, not authentic data.
        case=PilotPackageTests()
        case.setUp()
        _,files=case.build()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"pilot"
            write_package(root,files)
            p,t=prepare(root,case.items,copy.deepcopy(__import__("test_pilot_rights_registry").REVISIONS),
                        case.registry,case.review,config(),today=TODAY)
            self.assertFalse(p["pilot_data_thresholds_met"])
            self.assertIsNone(t)
            (root/"train.jsonl").write_text("changed",encoding="utf-8")
            with self.assertRaises(ValueError):
                prepare(root,case.items,__import__("test_pilot_rights_registry").REVISIONS,
                        case.registry,case.review,config(),today=TODAY)
