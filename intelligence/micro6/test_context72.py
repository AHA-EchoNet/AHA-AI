import unittest
from context72 import positions
from train_places import check_context


class TestContext(unittest.TestCase):
    def test_prefix(self):
        ids = positions(128,256)
        self.assertEqual(ids[:128],list(range(128)))
        self.assertEqual(ids[128:],ids[:128])

    def test_wrong_source(self):
        self.assertRaises(ValueError,positions,64,256)

    def test_boundary(self):
        self.assertEqual(check_context({"a":[([1]*257,3)]},256),256)
        self.assertRaises(ValueError,check_context,{"a":[([1]*258,3)]},256)
