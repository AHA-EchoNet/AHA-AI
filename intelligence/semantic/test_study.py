from study import training, development, grade
import unittest


class Protocol(unittest.TestCase):
    def test_balance(self):
        pool = dict(training())
        self.assertEqual((len(pool),sum(pool.values())),(544,272))
        self.assertTrue(set(pool).isdisjoint(t for t,_,_ in development()))

    def test_pairs(self):
        self.assertEqual(grade([0,1,0,-1],[(0,"a"),(1,"a"),(0,"b"),(1,"b")]),[3,1])

    def test_partial(self):
        self.assertRaises(ValueError,grade,[1],[(1,"a")])
