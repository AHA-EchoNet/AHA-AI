import unittest
from evaluate import cases, score


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(schema="aha/1", id=q["id"], answer=a, refs=r)
                     for q, _, a, r in cases()]

    def test_control(self):
        self.assertEqual(score(reversed(self.rows))["pairs"], [7, 7])

    def test_wrong_source(self):
        self.rows[8]["refs"] = ["a"]
        result = score(self.rows)
        self.assertEqual(result["grounded"], [5, 6])
        self.assertEqual(result["pairs"], [6, 7])

    def test_incomplete(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1]):
            self.assertRaises(ValueError, score, rows)

    def test_no_answer_in_request(self):
        for q, *_ in cases():
            self.assertEqual(set(q), set("schema id world question mode options sources".split()))
            if q["mode"] == "closed":
                self.assertFalse(q["sources"])

    def test_no_action(self):
        self.rows[0]["execute"] = True
        self.assertRaises(ValueError, score, self.rows)

    def test_pair_sensitivity(self):
        for i in range(1, len(self.rows), 2):
            self.rows[i]["answer"] = self.rows[i-1]["answer"]
        self.assertEqual(score(self.rows)["pairs"], [0, 7])
