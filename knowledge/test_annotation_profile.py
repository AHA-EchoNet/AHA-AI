import json
import tempfile
import unittest
from pathlib import Path
from annotation_profile import profile,summarize,sha,LANGS,SPLITS

def example(doc,sid,word="SECRET"):
    return (f"# newdoc id = {doc}\n# sent_id = {sid}\n# text = {word} går.\n"
            f"1\t{word}\t{word}\tNOUN\t_\t_\t2\tnsubj\t_\t_\n"
            "2\tgår\tgå\tVERB\t_\t_\t0\troot\t_\t_\n"
            "3\t.\t.\tPUNCT\t_\t_\t2\tpunct\t_\t_\n\n").encode()

class AnnotationTests(unittest.TestCase):
    def test_aggregate_not_text(self):
        r,d=profile(example("doc-a","sent-a"))
        self.assertEqual(r["tokens"],3);self.assertEqual(r["documents"],1)
        self.assertEqual(r["upos"],{"NOUN":1,"VERB":1,"PUNCT":1})
        self.assertEqual(r["relations"],{"nsubj":1,"root":1,"punct":1})
        self.assertNotIn("SECRET",json.dumps(r));self.assertNotIn("doc-a",json.dumps(r))
    def test_invalid_labels_and_cycles(self):
        raw=example("doc","s")
        for bad in [raw.replace(b"NOUN",b"SECRET"),raw.replace(b"2\tnsubj",b"3\tnsubj").replace(b"2\tpunct",b"1\tpunct"),raw.replace(b"# newdoc id = doc\n",b"")]:
            with self.assertRaises(ValueError):profile(bad)
    def fixture(self,root):
        f=[]
        for lang in LANGS:
            for split in SPLITS:
                name=lang+"-"+split+".conllu";raw=example(lang+"-"+split,"s")
                (root/name).write_bytes(raw)
                f.append({"language":lang,"split":split,"file":name,"sha256":sha(raw)})
        return {"format":"aha-normalized-annotation-profile-v1","dataset":"ndt-2","version":"2.0",
                "license_scope":"annotation_only","normalization_reviewed":True,"files":f}
    def test_six_splits_no_text_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=self.fixture(p);r=summarize(m,p)
            self.assertEqual(len(r["files"]),6)
            self.assertEqual(sum(v["tokens"] for v in r["files"].values()),18)
            self.assertFalse(r["original_text_exported"]);self.assertEqual(r["training_records_created"],0)
            self.assertNotIn("SECRET",json.dumps(r))
    def test_fail_cross_split_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=self.fixture(p)
            f=m["files"][1];raw=example("nb-train","different-sentence")
            (p/f["file"]).write_bytes(raw);f["sha256"]=sha(raw)
            with self.assertRaisesRegex(ValueError,"crosses"):summarize(m,p)
            f["sha256"]="0"*64
            with self.assertRaisesRegex(ValueError,"checksum"):summarize(m,p)
    def test_no_unreviewed_normalization(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=self.fixture(p);m["normalization_reviewed"]=False
            with self.assertRaises(ValueError):summarize(m,p)
    def test_priority_literature_metadata_and_scope(self):
        root=Path(__file__).parent
        d=json.loads((root/"literature-first-tranche-1.6.json").read_text(encoding="utf-8"))
        self.assertEqual(len(d["works"]),30)
        self.assertEqual(len({(r["author_id"],r["title"]) for r in d["works"]}),30)
        for r in d["works"]:
            self.assertIsNone(r["xml_sha256"]);self.assertFalse(r["training_approved"])
        self.assertEqual(d["imported_passages"],0)
        catalog=json.loads((root/"academy-sprakbanken-candidates-1.1.json").read_text(encoding="utf-8"))
        for r in catalog["sources"]:
            if r["id"] in ("ndt-2","norne"):
                self.assertEqual(r["text_import_status"],"blocked_pending_separate_rights_review")
                self.assertIn("annotations only",r["license_scope"])
if __name__=="__main__":unittest.main()
