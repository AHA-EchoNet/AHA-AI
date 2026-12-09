import json
import tempfile
import unittest
from pathlib import Path
from private_review_stage import stage,git,blob_id

REPO="Paradispartiet/Skrivekunstakademiet"
FILE="fag/skrivekunst/test.md"
RAW=b"# Test\nOriginal private fixture.\n## Another\nSecond paragraph.\n"

class PrivateStageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.checkout=self.root/"repo"
        self.checkout.mkdir()
        git(self.checkout,"init","-q")
        git(self.checkout,"config","user.name","Test")
        git(self.checkout,"config","user.email","test@example.invalid")
        file=self.checkout/FILE
        file.parent.mkdir(parents=True)
        file.write_bytes(RAW)
        git(self.checkout,"add",FILE)
        git(self.checkout,"commit","-qm","fixture")
        rev=git(self.checkout,"rev-parse","HEAD").decode().strip()
        self.item={"adapter":"writing","repository":REPO,"revision":rev,"path":FILE,"git_blob":blob_id(RAW)}
        self.plan={"format":"aha-private-review-plan-v1","sources":[self.item]}
        self.out=self.root/"review"

    def test_pinned_bytes_metadata_only(self):
        (self.checkout/FILE).write_text("Changed working tree")
        result=stage(self.plan,{REPO:self.checkout},self.out)
        self.assertEqual(result["candidates"],2)
        self.assertEqual(result["training_approved"],0)
        queue=json.loads((self.out/"review-001.json").read_text())
        self.assertNotIn("Original private fixture",json.dumps(queue))
        self.assertTrue(all(v["training_approved"] is False for v in queue["passages"].values()))
        self.assertFalse(result["production_corpus_created"])

    def test_mismatch_and_duplicate_fail_before_write(self):
        original=self.item["git_blob"]
        self.item["git_blob"]="0"*40
        with self.assertRaises(ValueError):
            stage(self.plan,{REPO:self.checkout},self.out)
        self.assertFalse(self.out.exists())
        self.item["git_blob"]=original
        self.plan["sources"].append(dict(self.item))
        with self.assertRaises(ValueError):
            stage(self.plan,{REPO:self.checkout},self.out)
        self.assertFalse(self.out.exists())

    def test_refuse_worktree_and_overwrite(self):
        with self.assertRaises(ValueError):
            stage(self.plan,{REPO:self.checkout},self.checkout/"review")
        stage(self.plan,{REPO:self.checkout},self.out)
        with self.assertRaises(FileExistsError):
            stage(self.plan,{REPO:self.checkout},self.out)
