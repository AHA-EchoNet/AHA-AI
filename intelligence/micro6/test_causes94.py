import unittest
from causes94 import answer,parse
from check94 import check


class Causes(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(check(),dict(correct=128,questions=128,quotes=96))

    def test_exclusivity(self):
        text = "Skaden skyldtes frost. Regn bidro til skaden."
        a = answer(text,"Skyldtes skaden bare frost?")
        self.assertEqual(a["status"],"no")
        self.assertEqual(a["evidence"][0]["quote"],"Regn bidro til skaden.")
        self.assertEqual(answer(text,"Bidro frost til skaden?")["status"],"yes")

    def test_quote(self):
        text = "Notat. Sterk vind bidro til skaden. Sterk vind bidro ikke til skaden."
        r = answer(text,"Bidro sterk vind til skaden?")
        self.assertEqual(r["status"],"conflict")
        self.assertEqual(len(r["evidence"]),2)
        for s in r["evidence"]:
            self.assertEqual(s["quote"],text[s["start"]:s["end"]])

    def test_scope(self):
        for s in ("Vinden bidro til skaden?", "Regn eller vind bidro til skaden.",
                  "Sterk vind bidro til skaden.", "Vind kan ha utløst skaden."):
            self.assertEqual(answer(s,"Skyldtes skaden bare vind?",extended=True)["status"],"unknown")

    def test_replacement(self):
        s = "Stansen skyldtes ikke motoren, men bremsene."
        for cause,label in [("motoren","no"),("bremsene","yes")]:
            r = answer(s,f"Bidro {cause} til stansen?",extended=True)
            self.assertEqual(r["status"],label)

    def test_unsupported(self):
        for q in ("Bidro vinden til vinden?","Skyldtes skaden bare regn eller vind?",
                  "Hva skjedde?","Bidro ikke vinden til skaden?"):
            self.assertRaises(ValueError,parse,q)

    def test_focused_cause(self):
        s = "Det var utelukkende erosjonen som utløste raset."
        self.assertEqual(answer(s,"Skyldtes raset bare erosjonen?",extended=True)["status"],"yes")
