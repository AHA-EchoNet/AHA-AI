import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from reviewed_pilot import preflight, pilot, private_destination

CID="a"*64


def fake_rows(split,count,groups):
    return [{"id":f"{split}-{i}","group_id":f"{split}-g{i%groups}",
             "fingerprint":f"{split}-text{i}","canonical_fact_ids":[f"{split}-f{i}"],
             "language":"nb","kind":"subject","text":"Synthetic fixture, not actual approved content.",
             "source":{"url":"https://example.org/test","rights":"test-only",
                       "reviewer":"fixture","revision":"fixture"}}
            for i in range(count)]


def fake_loader(mode="reviewed",small=False):
    def load(root,split):
        rows=(fake_rows("train",100,10) if split=="train"
              else fake_rows("validation",20,3))
        if small: rows=rows[:1]
        return CID,mode,rows,"b"*64
    return load


class PilotTests(unittest.TestCase):
    def test_plan_uses_only_trainer_splits(self):
        with patch("reviewed_pilot.checked_trainer_rows",side_effect=fake_loader()) as reader:
            plan=preflight("unused",CID)
            self.assertTrue(plan["ready"])
            self.assertEqual(plan["trainer_splits"]["train"]["records"],100)
            self.assertEqual([c.args[1] for c in reader.call_args_list],["train","validation"])

    def test_demo_and_wrong_corpus(self):
        with patch("reviewed_pilot.checked_trainer_rows",side_effect=fake_loader("demo")):
            with self.assertRaisesRegex(ValueError,"reviewed"):
                preflight("unused",CID)
        with patch("reviewed_pilot.checked_trainer_rows",side_effect=fake_loader()):
            with self.assertRaises(ValueError):
                preflight("unused","c"*64)

    def test_small_corpus_blocks_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"output"
            with patch("reviewed_pilot.checked_trainer_rows",side_effect=fake_loader(small=True)):
                self.assertFalse(preflight("unused",CID)["ready"])
                with self.assertRaisesRegex(ValueError,"Pilot blocked"):
                    pilot("unused",CID,out)
            self.assertFalse(out.exists())

    def test_academy_requires_review_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "blocked"
            with patch("reviewed_pilot.checked_trainer_rows", side_effect=fake_loader(mode="demo")):
                with self.assertRaisesRegex(ValueError, "reviewed corpus"):
                    pilot("unused", CID, out, preset="academy-3")
            self.assertFalse(out.exists())

    def test_preset_and_batch_forwarding(self):
        for name, size in (("wide-long", 8), ("academy-3", 1)):
            with tempfile.TemporaryDirectory() as tmp, patch(
                "reviewed_pilot.checked_trainer_rows", side_effect=fake_loader()
            ), patch("reviewed_pilot.fit"), patch("reviewed_pilot.evaluate", return_value={}), patch(
                "train.train", return_value={"corpus_id": CID, "mode": "reviewed"}
            ) as trainer:
                options = {} if name == "wide-long" else {"preset": name}
                pilot("unused", CID, Path(tmp) / "run", **options)
                self.assertEqual(trainer.call_args.kwargs["preset"], name)
                self.assertEqual(trainer.call_args.kwargs["batch_size"], size)
                self.assertFalse(trainer.call_args.kwargs["allow_demo"])

    def test_overlap(self):
        def load(root,split):
            cid,mode,rows,h=fake_loader()(root,split)
            rows[0]["canonical_fact_ids"]=["same-fact"]
            return cid,mode,rows,h
        with patch("reviewed_pilot.checked_trainer_rows",side_effect=load):
            with self.assertRaisesRegex(ValueError,"Cross-split overlap"):
                preflight("unused",CID)

    def test_source_metadata_and_language(self):
        for key,value in [("language","en"),("canonical_fact_ids",[])]:
            def load(root,split):
                cid,mode,rows,h=fake_loader()(root,split)
                rows[0][key]=value
                return cid,mode,rows,h
            with patch("reviewed_pilot.checked_trainer_rows",side_effect=load):
                with self.assertRaises(ValueError):
                    preflight("unused",CID)

    def test_outside_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/".git").mkdir()
            with self.assertRaisesRegex(ValueError,"outside"):
                private_destination(root/"new")


if __name__=="__main__":
    unittest.main()
