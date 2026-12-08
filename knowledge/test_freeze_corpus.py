import json
import tempfile
import unittest
from pathlib import Path

from freeze_corpus import freeze, verify

DEMO = Path(__file__).parent/"examples"/"demo.jsonl"


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_demo_freeze(self):
        report = freeze([DEMO], self.root/"corpus", demo=True)
        self.assertEqual(report["mode"], "demo")
        self.assertEqual(sum(s["records"] for s in report["splits"].values()), 12)
        self.assertEqual(verify(self.root/"corpus")["files"], report["files"])

    def test_deterministic(self):
        one = freeze([DEMO], self.root/"one", demo=True)
        two = freeze([DEMO], self.root/"two", demo=True)
        self.assertEqual(one["corpus_id"], two["corpus_id"])

    def test_separated_exam(self):
        out = self.root/"corpus"
        freeze([DEMO], out, demo=True)
        self.assertEqual({p.name for p in (out/"trainer").iterdir()},
                         {"train.jsonl", "validation.jsonl"})
        exam = [json.loads(x) for x in (out/"evaluation"/"exam.jsonl").read_text().splitlines()]
        train = [json.loads(x) for x in (out/"trainer"/"train.jsonl").read_text().splitlines()]
        self.assertTrue(exam)
        self.assertFalse({r["group_id"] for r in exam} & {r["group_id"] for r in train})

    def test_production_rejects_demo(self):
        with self.assertRaises(ValueError):
            freeze([DEMO], self.root/"corpus")
        self.assertFalse((self.root/"corpus").exists())

    def test_tampering(self):
        out = self.root/"corpus"
        freeze([DEMO], out, demo=True)
        with (out/"trainer"/"train.jsonl").open("ab") as f:
            f.write(b"changed")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            verify(out)

    def test_manifest_tampering(self):
        out = self.root/"corpus"
        freeze([DEMO], out, demo=True)
        with (out/"manifest.json").open("ab") as f:
            f.write(b" ")
        with self.assertRaisesRegex(ValueError, "Manifest checksum"):
            verify(out)

    def test_no_overwrite(self):
        out = self.root/"corpus"
        freeze([DEMO], out, demo=True)
        with self.assertRaises(ValueError):
            freeze([DEMO], out, demo=True)

    def test_duplicate_file(self):
        with self.assertRaisesRegex(ValueError, "Duplicate input"):
            freeze([DEMO, DEMO], self.root/"corpus", demo=True)

    def test_missing_split(self):
        p = self.root/"single.jsonl"
        p.write_text(DEMO.read_text().splitlines()[0]+"\n")
        with self.assertRaisesRegex(ValueError, "All three splits"):
            freeze([p], self.root/"corpus", demo=True)

    def test_input_order(self):
        lines = DEMO.read_bytes().splitlines(keepends=True)
        a, b = self.root/"a.jsonl", self.root/"b.jsonl"
        a.write_bytes(b"".join(lines[:6]))
        b.write_bytes(b"".join(lines[6:]))
        one = freeze([a,b], self.root/"one", demo=True)
        two = freeze([b,a], self.root/"two", demo=True)
        self.assertEqual(one["corpus_id"], two["corpus_id"])


if __name__ == "__main__":
    unittest.main()
