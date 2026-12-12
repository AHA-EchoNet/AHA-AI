import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from foundation_preflight import preflight
from private_review_stage import git,blob_id,MAX_FILES,MAX_TOTAL_BYTES
from source_review import source_identity

REPO="Paradispartiet/Skrivekunstakademiet"
A="fag/skrivekunst/a.md"
B="fag/skrivekunst/b.md"

class FoundationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.checkout=self.root/"repo";self.checkout.mkdir()
        git(self.checkout,"init","-q")
        git(self.checkout,"config","user.name","Test")
        git(self.checkout,"config","user.email","test@example.invalid")
        contents={A:b"# Lesson\nSynthetic secret fixture.\n",B:b"\xff\xfe"}
        for path,raw in contents.items():
            p=self.checkout/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        git(self.checkout,"add",".");git(self.checkout,"commit","-qm","fixture")
        rev=git(self.checkout,"rev-parse","HEAD").decode().strip()
        self.plan={"format":"aha-private-review-plan-v1","sources":[
          {"adapter":"writing","repository":REPO,"revision":rev,"path":p,"git_blob":blob_id(raw)}
          for p,raw in contents.items()]}
        self.checkouts={REPO:self.checkout};self.out=self.root/"preflight"
    def test_isolate_schema_failure_without_exporting_content(self):
        r=preflight(self.plan,self.checkouts,self.out)
        self.assertEqual(r["status_counts"],{"ready_for_local_review":1,"schema_blocked":1})
        self.assertEqual(r["review_candidates"],1)
        self.assertEqual(r["training_approved"],0)
        self.assertEqual(json.loads((self.out/"ready-plan.json").read_text())["sources"],self.plan["sources"][:1])
        self.assertNotIn("Synthetic secret fixture", (self.out/"preflight-report.json").read_text())
    def test_integrity_mismatch_aborts_even_after_valid_file(self):
        self.plan["sources"][1]["git_blob"]="0"*40
        with self.assertRaises(ValueError):preflight(self.plan,self.checkouts,self.out)
        self.assertFalse(self.out.exists())
    def test_duplicate_and_worktree_rejected(self):
        with self.assertRaises(ValueError):preflight(self.plan,self.checkouts,self.checkout/"output")
        self.plan["sources"].append(dict(self.plan["sources"][0]))
        with self.assertRaises(ValueError):preflight(self.plan,self.checkouts,self.out)
        self.assertFalse(self.out.exists())
    def test_public_metadata_plan_matches_inventory_and_bounds(self):
        here=Path(__file__).parent
        p=json.loads((here/"foundation-review-plan-1.0.json").read_text())
        d=json.loads((here/"foundation-inventory-1.0.json").read_text())
        self.assertEqual(p["sources"],[{k:v for k,v in r.items() if k!="bytes"} for r in d["sources"]])
        self.assertEqual(len(p["sources"]),d["files"])
        self.assertLessEqual(d["files"],MAX_FILES)
        self.assertLessEqual(sum(r["bytes"] for r in d["sources"]),MAX_TOTAL_BYTES)
        self.assertEqual(sum(r["bytes"] for r in d["sources"]),d["bytes"])
        self.assertEqual(Counter(r["adapter"] for r in p["sources"]),d["by_adapter"])
        self.assertEqual(len({r["git_blob"] for r in p["sources"]}),d["files"])
        for r in p["sources"]:
            source_identity(r["adapter"],r["repository"],r["revision"],r["path"])
        self.assertEqual(d["training_approved"],0)
        self.assertFalse(d["content_parsed"])
if __name__=="__main__":unittest.main()
