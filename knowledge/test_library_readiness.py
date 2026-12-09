import json
import tempfile
import unittest
from pathlib import Path
from library_readiness import build,inspect,private_destination
from source_review import approved_export

REV="a"*40
SOURCE={"verification":"verified","url":"https://example.org","supports":"meaning"}
LANG=json.dumps({"schema_version":1,"entries":[
    {"id":"sp-00001","status":"kildekontrollert","sources":[SOURCE],"headword":"test","meaning":"secret source text"},
    {"id":"sp-00002","status":"kandidat","sources":[]}]}).encode()
IDIOM=json.dumps({"schema_version":1,"language":"nb","entries":[
    {"id":"kl-00001","expression":"test expression","meaning":"secret source text","status":"utkast","sources":[SOURCE]},
    {"id":"kl-00002","expression":"second expression","meaning":"another meaning","status":"kildekontrollert","sources":[SOURCE]},
    {"id":"kl-00003","expression":"third expression","meaning":"another meaning","status":"utkast","sources":[]}]}).encode()


class LibraryReadinessTests(unittest.TestCase):
    def test_stage_counts_and_no_source_text(self):
        q,r=inspect(LANG,"language",REV)
        self.assertEqual(r["editorial_and_source_ready"],1)
        self.assertEqual(r["training_approved"],0)
        self.assertNotIn("secret source text",json.dumps(q))
        q,r=inspect(IDIOM,"idiom",REV)
        self.assertEqual(r["source_supported"],2)
        self.assertEqual(r["editorial_and_source_ready"],1)
        self.assertEqual(r["queued_for_review"],2)
        self.assertNotIn("test expression",json.dumps(q))
        with self.assertRaisesRegex(ValueError,"No explicitly approved"):
            approved_export(IDIOM,q)

    def test_bundle_private_and_nonoverwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"queue"
            r=build(LANG,IDIOM,REV,out)
            self.assertEqual(r["total_entries"],5)
            self.assertEqual(r["total_queued_for_review"],3)
            self.assertEqual(r["total_editorial_and_source_ready"],2)
            self.assertFalse(r["production_corpus_created"])
            self.assertEqual(set(p.name for p in out.iterdir()),
                             {"language-review.json","idiom-review.json","readiness.json"})
            with self.assertRaises(FileExistsError):
                build(LANG,IDIOM,REV,out)

    def test_reject_git_worktree_and_unpinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/".git").mkdir()
            with self.assertRaises(ValueError):
                private_destination(root/"review")
            with self.assertRaises(ValueError):
                inspect(LANG,"language","main")
