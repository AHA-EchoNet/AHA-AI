import unittest
try:
    import numpy
except ImportError:
    raise unittest.SkipTest("NumPy required")
from relation75 import train, bank, TRAIN, run


class Relations(unittest.TestCase):
    def test_direction(self):
        model,_ = train(list(bank(TRAIN)))
        question = ". Førte vinden til raset?"
        self.assertIs(model("Raset ble forårsaket av vinden"+question),True)
        self.assertIs(model("Vinden ble forårsaket av raset"+question),False)

    def test_unsupported(self):
        model,_ = train(list(bank(TRAIN)))
        for s in ("Raset ble stoppet av vinden","Vinden forårsaket ikke raset",
                  "Vinden forårsaket flommen","Vinden forårsaket vinden"):
            self.assertIsNone(model(s+". Førte vinden til raset?"))

    def test_coverage(self):
        result = run()
        self.assertEqual(result["original"]["transfer"]["abstain"],128)
        self.assertEqual(result["expanded"]["transfer"]["complete"],16)
        self.assertEqual(result["expanded"]["unseen"]["abstain"],128)
