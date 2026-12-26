import json
import tempfile
import unittest
from pathlib import Path
from collections import Counter
from norwegian_sentence_curriculum import records
from norwegian_grammar import records as original
from knowledge import normalize, split_for
from freeze_corpus import freeze

class SentenceCurriculumTests(unittest.TestCase):
    def test_inventory(self):
        rows=list(records())
        self.assertEqual(len(rows),64)
        self.assertEqual(len({r["id"] for r in rows}),64)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),
                         {"train":32,"validation":16,"test":16})
        combined=list(original())+rows
        self.assertEqual(len({normalize(r)["fingerprint"] for r in combined}),400)
        groups={}
        for r in combined:
            key=r["canonical_fact_ids"][0]
            self.assertEqual(groups.setdefault(key,r["group_id"]),r["group_id"])

    def test_answers(self):
        rows={r["id"]:r["content"]["answer"] for r in records()}
        self.assertEqual(rows["grammar-v2:verb-skrive:question"],"Skriver Ada?")
        self.assertEqual(rows["grammar-v2:verb-skrive:subordinate"],"Ada ikke skrev")
        self.assertEqual(rows["grammar-v2:verb-skrive:negation"],"Ada skriver ikke.")
        self.assertEqual(rows["grammar-v2:verb-skrive:inversion"],"Nå skriver Ada.")

    def test_demo_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"sentences.jsonl"
            path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records()),encoding="utf-8")
            with self.assertRaises(ValueError):
                freeze([path],root/"production")
            report=freeze([path],root/"demo",demo=True)
            self.assertEqual(report["report"]["records"],64)
            self.assertEqual(report["report"]["exam_questions"],16)

if __name__=="__main__":
    unittest.main()
