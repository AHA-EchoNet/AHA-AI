import unittest
from order.run import cases


class TestOrder(unittest.TestCase):
    def test_split(self):
        train,test = [{t for k,t,y in cases(flag)} for flag in (False,True)]
        self.assertFalse(train & test)
        self.assertEqual(len(test),480)

    def test_reverse(self):
        for flag in (False,True):
            labels = [y for k,t,y in cases(flag)]
            self.assertEqual(labels,[0,1,1,0]*(len(labels)//4))
