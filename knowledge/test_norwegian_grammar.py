import tempfile
import unittest
from pathlib import Path

from norwegian_grammar import records, write
from knowledge import normalize, split_for
from freeze_corpus import freeze


class GrammarTests(unittest.TestCase):
    def test_counts_and_unique_text(self):
        rows=list(records())
        self.assertEqual(len(rows),336)
        self.assertEqual(len({r["id"] for r in rows}),336)
        self.assertEqual(len({normalize(r)["fingerprint"] for r in rows}),336)
        self.assertEqual(len({r["group_id"] for r in rows}),32)

    def test_balanced_lexeme_splits(self):
        rows=list(records())
        self.assertEqual({s:sum(split_for(r["group_id"])==s for r in rows)
                          for s in ("train","validation","test")},
                         {"train":168,"validation":84,"test":84})
        fact_splits={}
        for row in rows:
            key=row["canonical_fact_ids"][0]
            self.assertEqual(fact_splits.setdefault(key,split_for(row["group_id"])),
                             split_for(row["group_id"]))

    def test_bok_and_neuter(self):
        rows={r["id"]:r["content"]["answer"] for r in records()}
        self.assertEqual(rows["grammar:noun-bok:1"],"bøker")
        self.assertEqual(rows["grammar:noun-hus:3"],"fint")
        self.assertEqual(rows["grammar:noun-bil:3"],"fin")
        self.assertEqual(rows["grammar:verb-skrive:2"],"I går skrev Ada i stuen.")
        self.assertEqual(rows["grammar:verb-skrive:3"],"Ada ikke skriver")

    def test_demo_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"grammar.jsonl"
            self.assertEqual(write(path),336)
            with self.assertRaises(ValueError):
                freeze([path],root/"production")
            report=freeze([path],root/"demo",demo=True)
            self.assertEqual(report["report"]["exam_questions"],84)
            self.assertEqual(report["report"]["records"],336)


if __name__=="__main__":
    unittest.main()
