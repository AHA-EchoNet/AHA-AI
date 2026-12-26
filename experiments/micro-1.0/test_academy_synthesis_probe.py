"""Verify the authored probe's question protocol before neural inference."""
import unittest
from academy_synthesis_probe import exam_tasks

class AcademySynthesisProbeTests(unittest.TestCase):
    def test_exam_inventory(self):
        tasks=exam_tasks()
        self.assertEqual(len(tasks),28)
        self.assertEqual(len({t["id"] for t in tasks}),28)
        for t in tasks:
            self.assertTrue(t["overlap_checks"])
            self.assertTrue(0<=t["correct"]<len(t["options"]))
    def test_relation_instructions(self):
        tasks={t["id"]:t for t in exam_tasks()}
        self.assertIn("synonym",tasks["sem:rolig-synonym"]["question"])
        self.assertIn("motsetning",tasks["sem:rolig-antonym"]["question"])
        self.assertIn("kunde",tasks["sem:kunde-verb"]["question"])
    def test_dialectical_passages_individually_checked(self):
        for t in exam_tasks():
            if t["id"].startswith("dial:"):
                self.assertEqual(len(t["overlap_checks"]),2)
                self.assertTrue(all(p in t["text"] for p in t["overlap_checks"]))

if __name__=="__main__":
    unittest.main()
