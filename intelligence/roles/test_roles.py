import unittest
from roles.run import *


class Roles(unittest.TestCase):
    def test_roles(self):
        d={t:y for _,t,y in cases("Eva","Jan",VERBS[0])}
        self.assertEqual(len(d),16)
        self.assertEqual(d["Jan ble hjulpet av Eva. Var det Eva som hjalp?"],0)
        self.assertEqual(d["Eva hjalp Jan. Ble Eva hjulpet?"],1)

    def test_schedule(self):
        for a,b in zip(schedule(42,1),schedule(42,8),strict=True):
            self.assertEqual([x[2] for x in a],[x[2] for x in b])
            self.assertEqual(sum(x[2] for x in a),8)

    def test_split(self):
        self.assertFalse(set(TRAIN)&set(TEST))
        self.assertFalse(set(sum(VERBS,()))&set(sum(UNSEEN,())))
