import unittest
from voice.run import exam,marker


class Voice(unittest.TestCase):
    def test_balance(self):
        cases=list(exam())
        self.assertEqual(len(cases),4096)
        for k,s,w,o,a in cases:
            self.assertEqual(len(w),7+2*s)
            self.assertEqual(sorted(o,key=w.index)[int(k>=4)],a)

    def test_shortcut(self):
        for k,s,w,o,a in exam():
            self.assertEqual(marker(w),k in (3,4))
