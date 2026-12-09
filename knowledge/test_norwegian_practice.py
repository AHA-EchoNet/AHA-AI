import tempfile
import unittest
from pathlib import Path

from norwegian_practice import records, write, FAMILIES
from freeze_corpus import freeze
from knowledge import split_for, normalize


class PracticeTests(unittest.TestCase):
    def test_record_counts(self):
        rows=list(records())
        self.assertEqual(len(rows),480)
        self.assertEqual(len({r["id"] for r in rows}),480)
        self.assertEqual(len({normalize(r)["fingerprint"] for r in rows}),480)
        self.assertEqual(sum(r["kind"]=="quiz" for r in rows),192)

    def test_family_isolation(self):
        rows=list(records())
        groups={r["group_id"] for r in rows}
        self.assertEqual(len(groups),len(FAMILIES))
        self.assertEqual({s:sum(split_for(r["group_id"])==s for r in rows)
                          for s in ("train","validation","test")},
                         {"train":320,"validation":80,"test":80})

    def test_answers_in_question(self):
        for r in records():
            if r["kind"]=="quiz":
                self.assertIn(r["content"]["answer"],r["content"]["question"])

    def test_freeze_demo_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"practice.jsonl"
            self.assertEqual(write(p),480)
            with self.assertRaises(ValueError):
                freeze([p],root/"production")
            report=freeze([p],root/"demo",demo=True)
            self.assertEqual(report["report"]["records"],480)
            self.assertEqual(report["report"]["exam_questions"],32)
            self.assertEqual(report["mode"],"demo")

    def test_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"a.jsonl",Path(tmp)/"b.jsonl"
            write(a);write(b)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            with self.assertRaises(FileExistsError):
                write(a)


if __name__=="__main__":
    unittest.main()
