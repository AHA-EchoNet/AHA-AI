import unittest
from transfer.run import blocks,batches


class Transfer(unittest.TestCase):
    def test_split(self):
        train = {t for row in blocks() for t,y in row}
        test = {t for row in blocks(True) for t,y in row}
        self.assertEqual(len(test),480)
        self.assertFalse(train & test)

    def test_balance(self):
        for batch in batches(42):
            for i in range(3):
                self.assertEqual([y for t,y in batch[i::3]],[0,1,1,0])

    def test_consistency(self):
        pairs = [(t,y) for row in blocks() for t,y in row]
        self.assertEqual(len(set(pairs)),len(dict(pairs)))
