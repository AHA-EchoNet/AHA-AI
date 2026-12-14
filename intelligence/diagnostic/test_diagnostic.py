import unittest
from diagnostic.run import tasks, SETS


class Diagnostic(unittest.TestCase):
    def test_split(self):
        texts = [t for names in SETS.values() for _,t,_ in tasks(names)]
        self.assertEqual(len(set(texts)),128)

    def test_inverse(self):
        data = dict((t,y) for _,t,y in tasks([("Eva","Per")]))
        self.assertEqual(data["Eva kom før Per. Kom Eva før Per?"],0)
        self.assertEqual(data["Per kom etter Eva. Kom Eva før Per?"],0)
        self.assertEqual(data["Per kom etter Eva. Kom Per før Eva?"],1)
        self.assertEqual(data["Per hjalp Eva. Var det Eva som hjalp?"],1)
