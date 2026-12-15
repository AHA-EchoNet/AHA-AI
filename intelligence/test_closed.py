import unittest
from closed import questions, grade


class Closed(unittest.TestCase):
    def test_export(self):
        self.assertEqual(len(questions()), 8)
        for q, _ in questions():
            self.assertEqual(q["mode"], "closed")
            self.assertFalse(q["sources"])

    def test_reference(self):
        rows = [dict(id=q["id"], answer=q["options"][0]) for q, _ in questions()]
        result = grade(rows)
        self.assertEqual((result["correct"], result["pairs"], result["switches"]), (3, 0, 0))
        self.assertRaises(ValueError, grade, rows[::-1])

    def test_perfect(self):
        rows = [dict(id=q["id"], answer=a) for q, a in questions()]
        result = grade(rows)
        self.assertEqual((result["correct"], result["pairs"], result["switches"]), (8, 4, 4))
