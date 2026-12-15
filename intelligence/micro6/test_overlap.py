import unittest
from overlap import measure


class Overlap(unittest.TestCase):
    def setUp(self):
        self.words = " ".join(map(str,range(16)))

    def test_exact(self):
        t = measure([("a","Å b"),("a","a\u030a, B!"),("b","å b")])["total"]
        self.assertEqual((t["same"],t["other"],t["remaining"]), (2,2,2))

    def test_window_union(self):
        t = measure([("a",self.words),("b","new "+self.words+" end")])["total"]
        self.assertEqual((t["partial_other"],t["remaining"]), (16,18))

    def test_short(self):
        t = measure([("a",self.words),("a"," ".join(map(str,range(11))))])["total"]
        self.assertEqual(t["remaining"],27)

    def test_attribution(self):
        t = measure([("a",self.words),("b",self.words+" new"),
                     ("b",self.words+" new end")])["total"]
        self.assertEqual((t["partial_other"],t["partial_same"]), (32,1))
        self.assertEqual(t["remaining"],18)

    def test_grouping(self):
        with self.assertRaises(ValueError):
            measure([("a","first"),("b","second"),("a","third")])
