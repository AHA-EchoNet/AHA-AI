import copy
import unittest
from datetime import date
from pilot_language_exam import DIMENSIONS, validate_tasks, summarize

TODAY=date(2026,12,12)


class LanguageExamTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(id=str(i),text="En fiktiv tekst om en rød sykkel.",source="literature",group=str(i)) for i in range(3)]
        self.binding=dict(holdout_plan_sha256="a"*64,holdout_review_sha256="b"*64)
        self.doc=dict(format="aha-private-language-exam-v1",**self.binding,tasks=[
            dict(id=f"{d}-{i}",holdout_id=str(i),dimension=d,question=f"Fiktiv {d} oppgave {i}?",
                 options=["Rød","Blå"],correct=0,evidence_quote="rød sykkel",
                 rationale="Fiktiv testbegrunnelse",reviewer="Fixture",reviewed_on=TODAY.isoformat(),reviewed=True)
            for d in DIMENSIONS for i in range(3)])

    def test_complete_coverage(self):
        r=validate_tasks(self.doc,self.rows,self.binding,today=TODAY)
        self.assertTrue(r["thresholds_met"])
        self.assertEqual(r["tasks"],18)
        self.assertFalse(r["linguistic_validity_independently_verified"])

    def test_missing_dimension_and_same_group(self):
        d=copy.deepcopy(self.doc)
        d["tasks"]=d["tasks"][3:]
        self.assertIn("vocabulary",validate_tasks(d,self.rows,self.binding,today=TODAY)["blocked_dimensions"])
        rows=[dict(r,group="same") for r in self.rows]
        self.assertFalse(validate_tasks(self.doc,rows,self.binding,today=TODAY)["thresholds_met"])

    def test_reject_bad_evidence_and_unreviewed(self):
        for field,value in (("evidence_quote","grønn"),("holdout_id","unknown"),("reviewed",False),
                            ("reviewed_on","2027-01-01"),("correct",True),("options",["Rød"," rød "])):
            d=copy.deepcopy(self.doc)
            d["tasks"][0][field]=value
            with self.assertRaises(ValueError):
                validate_tasks(d,self.rows,self.binding,today=TODAY)

    def test_duplicate_and_changed_binding(self):
        d=copy.deepcopy(self.doc)
        d["tasks"].append(dict(d["tasks"][0],id="new",options=["Blå","Rød"],correct=1))
        with self.assertRaisesRegex(ValueError,"Repeated"):
            validate_tasks(d,self.rows,self.binding,today=TODAY)
        with self.assertRaises(ValueError):
            validate_tasks(self.doc,self.rows,dict(self.binding,holdout_review_sha256="c"*64),today=TODAY)

    def test_abstentions_are_not_removed_from_denominator(self):
        tasks=self.doc["tasks"]
        before={t["id"]:None for t in tasks}
        after={t["id"]:0 for t in tasks}
        after[tasks[0]["id"]]=1
        r=summarize(tasks,before,after)
        self.assertEqual(r["overall"]["baseline_abstained"],18)
        self.assertEqual(r["overall"]["candidate_correct"],17)
        self.assertEqual(r["overall"]["candidate_accuracy"],17/18)
        self.assertFalse(r["production_ready"])
        with self.assertRaises(ValueError):
            summarize(tasks,{},after)


if __name__=="__main__":
    unittest.main()
