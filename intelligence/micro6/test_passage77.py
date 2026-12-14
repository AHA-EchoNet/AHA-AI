import unittest
from passage77 import inspect


class Passage(unittest.TestCase):
    def test_offsets(self):
        text = "Det var 7. juni. Skadene førte til stenging. Bygget var tomt."
        result = inspect(text,"skadene","stenging")
        ref, = result["evidence"]
        self.assertEqual(text[ref["start"]:ref["end"]],"Skadene førte til stenging.")

    def test_chain(self):
        r = inspect("B skapte C. Det regnet. A skapte B.","a","c")
        self.assertEqual(r["status"],"chain")
        self.assertEqual([v["quote"] for v in r["evidence"]],["A skapte B.","B skapte C."])

    def test_uncertain(self):
        for s in ("Regnet eller vinden utløste raset.","Regnet utløste kanskje raset."):
            self.assertEqual(inspect(s,"regnet","raset")["status"],"uncertain")

    def test_conflict(self):
        r = inspect("Regnet utløste raset. Det var natt. Raset skyldtes ikke regnet.","regnet","raset")
        self.assertEqual(r["status"],"conflict")
        self.assertEqual(len(r["evidence"]),2)
