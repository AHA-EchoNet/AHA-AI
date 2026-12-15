import unittest
from collections import Counter
from micro5.run import banks
from micro5.corpus import *


class Corpus(unittest.TestCase):
    def test_audit(self):
        self.assertEqual(audit(),1536)
        self.assertFalse(set(PEOPLE)&set(HELD))
        self.assertFalse(set(ACTIONS)&set(NEW))

    def test_banks(self):
        data=banks()
        self.assertEqual(list(map(len,data)),[160,160,160,1024,128,128,128,128,24])
        for bank in data[4:]:
            self.assertEqual(len(set(t for t,y in bank)),len(bank))
            for a,b in zip(bank[::2],bank[1::2]):
                self.assertEqual(a[1]+b[1],1)

    def test_schedule(self):
        expected=Counter(item for pair in training() for item in pair)
        for seed in (42,43,44):
            batches=list(schedule(seed))
            self.assertEqual(len(batches),192)
            self.assertTrue(all(len(b)==20 and sum(y for _,y in b)==10 for b in batches))
            self.assertEqual(Counter(x for b in batches for x in b[:16]),expected+expected)

    def test_evidence(self):
        for held in (True,False):
            for topic,a,b,q,yes in pairs(held):
                if topic=="evidence":
                    self.assertIn(" av ",a)
                    self.assertEqual(a.replace(" av "," etter " if held else " før ",1),b)
                    self.assertTrue(yes)
