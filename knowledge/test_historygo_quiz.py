import copy
import hashlib
import json
import unittest

from historygo_quiz import export


class HistoryGoQuizTests(unittest.TestCase):
    def setUp(self):
        self.q = {"id": "q1", "number": 1, "question": "What is 2+2?",
                  "options": ["3", "4"], "answer": "4", "answerIndex": 1,
                  "knowledge": "Two plus two equals four.",
                  "primary_knowledge_unit_id": "demo-math", "sourceQuestionId": "q1"}
        self.doc = {"sets": [{"set_id": "s1", "title": "Demo", "questions": [self.q]}]}
        self.review = {
            "revision": "a"*40, "path": "data/quiz/demo.json", "layout": "sets",
            "questions": {"q1": {"training_approved": True, "redistribution_approved": True,
                "public_content": True, "rights": "Synthetic fixture", "reviewer": "test",
                "canonical_fact_ids": ["demo:addition"], "group_id": "demo:math"}}
        }

    def run_export(self):
        raw = json.dumps(self.doc).encode()
        self.review["sha256"] = hashlib.sha256(raw).hexdigest()
        return export(raw, self.review)

    def test_full_quiz(self):
        rows = self.run_export()
        self.assertEqual(rows[0]["content"]["answer"], "4")
        self.assertEqual(rows[0]["origin"]["knowledge_unit"], "demo-math")
        self.assertIn("a"*40, rows[0]["source"]["url"])

    def test_card(self):
        self.doc = {"cards": [{"card_id": "c1", "title": "Demo", "questions": [self.q]}]}
        self.review["layout"] = "cards"
        self.review["path"] = "data/quizcards/demo.json"
        self.review["questions"]["c1:1"] = self.review["questions"].pop("q1")
        self.assertEqual(self.run_export()[0]["origin"]["source_question_id"], "q1")

    def test_bad_answer(self):
        self.q["answerIndex"] = 0
        with self.assertRaises(ValueError):
            self.run_export()

    def test_unapproved(self):
        self.review["questions"]["q1"]["training_approved"] = False
        with self.assertRaises(ValueError):
            self.run_export()

    def test_missing_fact(self):
        self.review["questions"]["q1"]["canonical_fact_ids"] = []
        with self.assertRaises(ValueError):
            self.run_export()

    def test_hash_mismatch(self):
        self.review["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            export(json.dumps(self.doc).encode(), self.review)

    def test_unknown_question(self):
        self.review["questions"]["missing"] = copy.deepcopy(self.review["questions"]["q1"])
        with self.assertRaises(ValueError):
            self.run_export()

    def test_unreviewed_question_excluded(self):
        other = dict(self.q, id="q2")
        self.doc["sets"][0]["questions"].append(other)
        self.assertEqual(len(self.run_export()), 1)

    def test_unpinned(self):
        self.review["revision"] = "main"
        with self.assertRaises(ValueError):
            self.run_export()


if __name__ == "__main__":
    unittest.main()
