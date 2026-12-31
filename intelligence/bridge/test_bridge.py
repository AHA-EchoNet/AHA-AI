import unittest
from bridge.run import rows,TRAIN,TEST


class Bridge(unittest.TestCase):
    def test_split(self):
        self.assertFalse(set(TRAIN)&set(TEST))
        self.assertEqual(len(list(rows(False))),1024)
        self.assertFalse({tuple(r[0]) for r in rows(True)} & {tuple(r[0]) for r in rows(False)})

    def test_voice(self):
        for words,names,actor,passive in rows(False):
            self.assertEqual(sorted(names,key=words.index)[int(passive)],actor)
            self.assertEqual(passive,"ble" in words)
            self.assertEqual(sum(w in TEST for w in words)==3,words[0]=="ifølge")
