import json
from pathlib import Path
import unittest

from review67 import locate
from train_places import protect_holdout


class Review(unittest.TestCase):
    def test_one_paragraph(self):
        self.assertEqual(locate([({"paragraph_id":0}, "en "*40)]), [])

    def test_group(self):
        rows = [({"paragraph_id":i}, " ".join(map(str, range(14)))) for i in range(4)]
        result = locate(rows)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["paragraphs"],4)
        self.assertEqual(result[0]["shared_windows"],3)

    def test_reserved(self):
        held = json.loads(Path(__file__).with_name("held67.json").read_text())
        self.assertEqual(len({p[k] for p in held.values() for k in ("yes","no")}),12)
        for key, pair in held.items():
            protect_holdout({key:dict(split="test")}, {key:pair})
            for name, p in [(key,dict(yes="X?",no="Y?")),("other",pair)]:
                self.assertRaises(ValueError,protect_holdout,{name:dict(split="train")},{name:p})

    def test_question_only(self):
        from train_places import compare
        banks = dict(train=[("train",0),("other",1)], test=[("a yes",0),("a no",1)])
        updates = []
        result = compare(banks, lambda t:int(t=="a no"), updates.extend,
                         [("yes",0),("no",1)])
        self.assertEqual(updates,banks["train"])
        for stage in result.values():
            self.assertEqual(stage["pairs"],1)
            self.assertEqual(stage["question_only"]["pairs"],0)
