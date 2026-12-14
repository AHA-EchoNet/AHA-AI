import json
import unittest
import test_train_places
from reviewed90 import ready,run


class Reviewed(unittest.TestCase):
    setUp = test_train_places.Gate.setUp

    def review(self):
        return dict(revision=self.rev,pairs=self.p,approvals=self.a)

    def test_open(self):
        rows,report = ready(self.root,self.review())
        self.assertEqual(rows["test"],[("b her?","Sted b",0),("b der?","Sted b",1)])
        self.assertNotIn("Sted",json.dumps(report))

    def test_closed(self):
        self.a["a"]["rights"] = 1
        self.a["b"]["reviewer"] = " "
        report = run(self.root,self.review(),None)
        self.assertEqual(report["missing"],{"rights":1,"reviewer":1})

    def test_revision(self):
        self.rev = "0"*40
        self.assertRaises(ValueError,ready,self.root,self.review())

    def test_changed(self):
        self.p["b"]["no"] = "Endret?"
        self.assertRaises(ValueError,ready,self.root,self.review())

    def test_approved_aggregate(self):
        from unittest.mock import patch
        try:
            import numpy as np
            import scipy
        except ImportError:
            raise unittest.SkipTest("NumPy and SciPy required")
        with patch("hybrid90.encoders",return_value=[lambda s:np.array([len(s),s.count("a")])]):
            report = run(self.root,self.review(),None)
        self.assertEqual(report["questions"],2)
        self.assertNotIn("Sted",json.dumps(report))
        self.assertIn("hybrid",report)
