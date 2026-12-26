import unittest
from copy import deepcopy
from academy_writing_editorial import summarize_case, DIMENSIONS, CRITICAL

def fixture():
    a = dict(reviewer="A", scores=dict.fromkeys(DIMENSIONS, 4),
             critical=dict.fromkeys(CRITICAL, False), anchor=True)
    b = deepcopy(a)
    b["reviewer"] = "B"
    return dict(id="synthetic-test", category="precision", reviews=[a,b])

class EditorialTests(unittest.TestCase):
    def test_agreement(self):
        r = summarize_case(fixture())
        self.assertEqual(r["total"],20)
        self.assertFalse(r["production_ready"])
        self.assertFalse(r["training_authorized"])
    def test_duplicate_reviewer(self):
        c=fixture()
        c["reviews"][1]["reviewer"]=" a "
        with self.assertRaises(ValueError): summarize_case(c)
    def test_third_required(self):
        c=fixture()
        c["reviews"][1]["scores"]["meaning"]=0
        with self.assertRaises(ValueError): summarize_case(c)
    def test_critical_preserved(self):
        c=fixture()
        c["reviews"][1]["critical"]["fabrication"]=True
        d=deepcopy(c["reviews"][0])
        d["reviewer"]="C"
        c["reviews"].append(d)
        self.assertTrue(summarize_case(c)["critical"]["fabrication"])
    def test_invalid_score(self):
        c=fixture()
        c["reviews"][0]["scores"]["meaning"]=True
        with self.assertRaises(ValueError): summarize_case(c)
    def test_anchor_disagreement(self):
        c=fixture()
        c["reviews"][1]["anchor"]=False
        d=deepcopy(c["reviews"][0])
        d["reviewer"]="C"
        c["reviews"].append(d)
        self.assertFalse(summarize_case(c)["anchor"])

if __name__=="__main__":
    unittest.main()
