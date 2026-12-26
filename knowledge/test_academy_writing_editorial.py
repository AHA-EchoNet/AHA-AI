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



from academy_writing_editorial import summarize_exam, compare_exams, CATEGORIES

def exam():
    rows=[]
    for category in sorted(CATEGORIES):
        for i in range(6):
            c=fixture()
            c.update(id=f"{category}-{i}", category=category)
            rows.append(c)
    return rows

class ExamTests(unittest.TestCase):
    def test_complete(self):
        r=summarize_exam(exam())
        self.assertEqual(r["overall"]["mean_total"],20)
        self.assertEqual(r["overall"]["anchors"],48)
        self.assertEqual(len(r["categories"]),8)
    def test_missing(self):
        with self.assertRaises(ValueError): summarize_exam(exam()[:-1])
    def test_duplicate(self):
        c=exam()
        c[1]["id"]=c[0]["id"]
        with self.assertRaises(ValueError): summarize_exam(c)
    def test_wrong_distribution(self):
        c=exam()
        c[0]["category"]=c[-1]["category"]
        with self.assertRaises(ValueError): summarize_exam(c)
    def test_comparison(self):
        a=dict(revision="baseline",exam_sha256="a"*64,cases=exam())
        b=deepcopy(a)
        b["revision"]="candidate"
        for r in b["cases"][0]["reviews"]:
            r["scores"]["meaning"]=0
            r["critical"]["meaning_change"]=True
        result=compare_exams(dict(a=a,b=b),"a")
        self.assertAlmostEqual(result["comparisons"]["b"]["mean_total_delta"],-4/48)
        self.assertEqual(result["comparisons"]["b"]["critical_cases_delta"],1)
        self.assertFalse(result["production_ready"])
    def test_mismatched_exam(self):
        a=dict(revision="baseline",exam_sha256="a"*64,cases=exam())
        b=deepcopy(a)
        b["exam_sha256"]="b"*64
        with self.assertRaises(ValueError): compare_exams(dict(a=a,b=b),"a")
    def test_mismatched_identity(self):
        a=dict(revision="baseline",exam_sha256="a"*64,cases=exam())
        b=deepcopy(a)
        b["cases"][0]["id"]="different"
        with self.assertRaises(ValueError): compare_exams(dict(a=a,b=b),"a")

if __name__=="__main__":
    unittest.main()
