import unittest
from tri78 import NEW, bank, gate, report


class Tri(unittest.TestCase):
    def test_balance(self):
        rows = list(bank(NEW,"skapte"))
        self.assertEqual(len(set(rows)),48)
        self.assertEqual(report(rows,[r[-1] for r in rows])["matrix"],
                         [[16,0,0],[0,16,0],[0,0,16]])

    def test_veto(self):
        for s,x,y,label in bank(NEW,"skapte"):
            self.assertEqual(gate(s,x,y,label),label)
            self.assertEqual(gate(s,x,y,2),2)
            for p in (0,1):
                if p!=label:
                    self.assertEqual(gate(s,x,y,p),2)

    def test_unsupported(self):
        for s in ("Vinden skapte kanskje bølgen.","Vinden skapte regnet.",
                  "Vinden skapte bølgen. Vinden skapte ikke bølgen."):
            for p in range(3):
                self.assertEqual(gate(s,"vinden","bølgen",p),2)
