import copy
import json
import unittest
from academy_semantic_contrast import build, grade, review_routes, summary, SOURCES
from pilot_quality_audit import digest

class SemanticContrastTests(unittest.TestCase):
    def sheet(self, text):
        return dict(format="aha-literature-review-worksheet-v1",archive_sha256="a"*64,
            works=[dict(path="fixture.xml",xml_sha256="b"*64,passages=[dict(risk="yellow",
            item=dict(source="literature",locator=["fixture.xml",1],text=text,
                      sha256=digest(text),group="fixture",split="validation"))])])

    def test_bank_exact_spans_and_keys(self):
        bank=build()
        self.assertEqual(len(bank["prompts"]),16)
        self.assertEqual(len(bank["answer_key"]),16)
        for p in bank["prompts"]:
            a=bank["answer_key"][p["id"]]
            s,e=p["target_span"]
            self.assertEqual(p["text"][s:e],p["target"])
            s,e=a["evidence_span"]
            self.assertTrue(p["text"][s:e])
            self.assertEqual(digest(p["text"]),p["text_sha256"])
            self.assertFalse(p["training_approved"])
            self.assertNotIn("correct_index",p)
            self.assertFalse(a["historical_claim_verified"])
            self.assertTrue(set(a["modern_dictionary_urls"])<=set(SOURCES.values()))

    def test_all_correct_and_partial(self):
        answers={k:a["correct_index"] for k,a in build()["answer_key"].items()}
        self.assertEqual(grade(answers)["correct"],16)
        self.assertEqual(grade({})["answered"],0)
        self.assertEqual(grade({"kunde-verb":1})["correct"],0)
        self.assertFalse(grade(answers)["model_evaluation"])

    def test_bad_answers(self):
        for bad in ({"unknown":0},{"kunde-verb":True},{"kunde-verb":-1},{"kunde-verb":2},{"kunde-verb":"0"},[]):
            with self.assertRaises(ValueError):
                grade(bad)

    def test_contrasting_and_uncertain_contexts(self):
        self.assertEqual(grade({"kunde-verb":0,"kunde-noun":1,"stand-uncertain":2,"aere-uncertain":2})["correct"],4)
        self.assertEqual(grade({"stand-uncertain":0,"aere-uncertain":1})["correct"],0)

    def test_private_routes_preserve_original(self):
        text="Han kunde tale om ære og sin pligt."
        sheet=self.sheet(text)
        before=copy.deepcopy(sheet)
        routes=review_routes(sheet)
        self.assertEqual(sheet,before)
        row=routes["rows"][0]
        self.assertEqual(row["original_text"],text)
        self.assertEqual(row["source"]["split"],"validation")
        self.assertEqual(len(row["annotations"]),3)
        for a in row["annotations"]:
            self.assertEqual(text[a["start"]:a["end"]],a["original"])
            self.assertEqual(a["decision"],"pending")
            self.assertEqual(a["contextual_meaning"],"")
            self.assertFalse(a["historical_claim_verified"])
        report=summary(routes)
        self.assertEqual(report["authentic_lookup_routes"],3)
        self.assertEqual(report["historical_glosses_verified"],0)
        self.assertEqual(report["training_approved"],0)
        self.assertNotIn(text,json.dumps(report))
        self.assertNotIn("fixture.xml",json.dumps(report))

    def test_blocked_source(self):
        sheet=self.sheet("Han kunde tale.")
        sheet["works"][0]["passages"][0]["risk"]="red"
        with self.assertRaises(ValueError):
            review_routes(sheet)

    def test_no_route_for_unmapped_word(self):
        self.assertEqual(summary(review_routes(self.sheet("Hvad mente han?")))["authentic_lookup_routes"],0)

if __name__=="__main__":
    unittest.main()
