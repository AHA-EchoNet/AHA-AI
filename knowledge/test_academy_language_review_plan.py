import copy
import json
import unittest
from academy_language_review_plan import plan
from pilot_decisions import prepare
from pilot_priority import preserve_review
from test_pilot_rights_registry import item
from pilot_quality_audit import digest


def passage(n,text,hint="missing"):
    return dict(item(n),text=text,sha256=digest(text),language_hint=hint)


class LanguageReviewPlanTests(unittest.TestCase):
    def setUp(self):
        self.items=[
            passage(1,"Hva skulle jeg gjøre etter at de gikk?","nb"),
            passage(2,"Dette er en fiktiv tekst om en utstilling i byen.","nb"),
            passage(3,"Hvad skulde han sige efter at de kom?"),
            passage(4,"Dette er en fiktiv tekst om et møte i byen."),
            passage(5,"Jeg heter Testperson og går hjem nå.","nb"),
            passage(6,"Dette er en fiktiv tekst om et bibliotek i byen.","nn"),
        ]

    def test_all_lanes_and_thresholds(self):
        ordered,report=plan(self.items)
        self.assertCountEqual(ordered,self.items)
        self.assertEqual(ordered[0],self.items[0])
        self.assertEqual(ordered[-1],self.items[4])
        r=report["splits"]["train"]
        self.assertEqual(r["lanes"],dict(modern_bokmal_review=1,metadata_only_review=1,
            separate_language_review=2,unresolved_language_review=1,blocked_risk=1))
        self.assertEqual(r["modern_review_candidates"],2)
        self.assertEqual(r["candidate_record_shortfall"],98)
        self.assertEqual(r["candidate_group_shortfall"],9)
        self.assertEqual(report["training_approved"],0)

    def test_deterministic_and_preserve_decisions(self):
        before=copy.deepcopy(self.items)
        ordered,report=plan(self.items)
        self.assertEqual((ordered,report),plan(reversed(self.items)))
        review=prepare(self.items)
        review[0].update(decision="reject",reviewer="Fictional reviewer",reason="Fixture")
        reordered=preserve_review(ordered,review)
        self.assertCountEqual(reordered,review)
        self.assertEqual(self.items,before)

    def test_mixed_signals_override_bokmal_metadata(self):
        x=passage(7,"Hva skulle han si om uttrykket ikkje?","nb")
        _,r=plan([x])
        self.assertEqual(r["splits"]["train"]["lanes"],{"separate_language_review":1})

    def test_no_private_details_or_approval(self):
        _,report=plan(self.items)
        s=json.dumps(report)
        for row in self.items:
            for private in (row["text"],row["sha256"],row["group"]):
                self.assertNotIn(private,s)
        self.assertFalse(report["language_verified"])
        self.assertFalse(report["training_started"])

    def test_duplicate_and_changed_split_rejected(self):
        for items in (self.items+self.items[:1],[dict(self.items[0],split="test")]):
            with self.assertRaises(ValueError):
                plan(items)


if __name__=="__main__":
    unittest.main()
