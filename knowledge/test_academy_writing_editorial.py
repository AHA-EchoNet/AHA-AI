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

class ResponseAccountingTests(unittest.TestCase):
    def with_responses(self):
        from academy_writing_editorial import response_metadata
        rows = exam()
        for row in rows:
            row["response"] = response_metadata("synthetic")
        return rows

    def test_metadata_without_text(self):
        from academy_writing_editorial import response_metadata
        m = response_metadata("private test answer")
        self.assertEqual(set(m), {"status", "sha256"})
        self.assertEqual(m["status"], "answered")
        self.assertEqual(len(m["sha256"]), 64)

    def test_blank_kept_in_denominator(self):
        from academy_writing_editorial import response_metadata
        rows = self.with_responses()
        rows[0]["response"] = response_metadata("  \n")
        for r in rows[0]["reviews"]:
            r["scores"] = dict.fromkeys(DIMENSIONS, 0)
            r["anchor"] = False
        result = summarize_exam(rows)
        self.assertEqual(result["overall"]["response_counts"]["blank"], 1)
        self.assertEqual(result["overall"]["cases"], 48)
        self.assertAlmostEqual(result["overall"]["mean_total"], 20*47/48)

    def test_blank_cannot_receive_credit(self):
        from academy_writing_editorial import response_metadata
        c = fixture()
        c["response"] = response_metadata("")
        with self.assertRaises(ValueError): summarize_case(c)

    def test_empty_cannot_be_accepted_as_answer(self):
        from academy_writing_editorial import response_metadata
        c = fixture()
        c["response"] = response_metadata("")
        c["response"]["status"] = "answered"
        with self.assertRaises(ValueError): summarize_case(c)

    def test_abstention_not_blank(self):
        from academy_writing_editorial import response_metadata
        c = fixture()
        c["response"] = response_metadata("Kan ikke avgjøres.", abstained=True)
        self.assertEqual(summarize_case(c)["response_status"], "abstention")
        with self.assertRaises(ValueError): response_metadata("", abstained=True)

    def test_legacy_unrecorded(self):
        self.assertEqual(summarize_exam(exam())["overall"]["response_counts"]["unrecorded"], 48)

    def test_invalid_digest(self):
        c = self.with_responses()[0]
        c["response"]["sha256"] = "not a digest"
        with self.assertRaises(ValueError): summarize_case(c)

    def test_compare_reports_blank_difference(self):
        from academy_writing_editorial import response_metadata
        a = dict(revision="base", exam_sha256="a"*64, cases=self.with_responses())
        b = deepcopy(a)
        b["cases"][0]["response"] = response_metadata("")
        for r in b["cases"][0]["reviews"]:
            r["scores"] = dict.fromkeys(DIMENSIONS, 0)
            r["anchor"] = False
        result = compare_exams(dict(a=a,b=b), "a")
        self.assertEqual(result["comparisons"]["b"]["response_count_deltas"]["blank"], 1)
        self.assertAlmostEqual(result["comparisons"]["b"]["mean_total_delta"], -20/48)

    def test_compare_rejects_missing_metadata(self):
        a = dict(revision="base", exam_sha256="a"*64, cases=self.with_responses())
        b = deepcopy(a)
        del b["cases"][0]["response"]
        with self.assertRaises(ValueError): compare_exams(dict(a=a,b=b), "a")
        b["cases"] = exam()
        with self.assertRaises(ValueError): compare_exams(dict(a=a,b=b), "a")


if __name__=="__main__":
    unittest.main()
