import copy
import json
import unittest
from academy_context_language import annotations, prepare, summary, QUESTIONS
from pilot_quality_audit import digest

class ContextLanguageTests(unittest.TestCase):
    def sheet(self, texts):
        items = [dict(source="literature", locator=["fixture.xml",i+1],
                      text=t, sha256=digest(t), group="fixture", split="train")
                 for i,t in enumerate(texts)]
        return dict(format="aha-literature-review-worksheet-v1", archive_sha256="a"*64,
                    works=[dict(path="fixture.xml", xml_sha256="b"*64,
                                passages=[dict(item=x,risk="yellow") for x in items])])

    def test_contrast_without_automatic_disambiguation(self):
        sheet = self.sheet(["Han kunde komme.", "En kunde kom.", "Han talte om ære."])
        study = prepare(sheet)
        self.assertEqual(len(study["rows"]),3)
        first, second = [r["annotations"][0] for r in study["rows"][:2]]
        self.assertEqual(first["category"],"ambiguity")
        self.assertEqual(first["question"],second["question"])
        for a in (first,second):
            self.assertEqual(a["contextual_meaning"],"")
            self.assertEqual(a["decision"],"pending")

    def test_concept_without_historical_spelling(self):
        study = prepare(self.sheet(["Dyd og ære."]))
        self.assertEqual(summary(study)["categories"],{"historical_concept":2})

    def test_whole_words_unicode_and_repetition(self):
        t = "Å se: Ære, ære; æresord og kundeord."
        a = annotations(t)
        self.assertEqual([x["original"] for x in a],["Ære","ære"])
        self.assertTrue(all(t[x["start"]:x["end"]]==x["original"] for x in a))

    def test_no_mutation_no_approval_and_private_summary(self):
        sheet = self.sheet(["Hvad er min pligt?"])
        before = copy.deepcopy(sheet)
        study = prepare(sheet)
        self.assertEqual(sheet,before)
        report = summary(study)
        self.assertEqual(report["training_approved"],0)
        self.assertEqual(report["reviewed_glosses"],0)
        self.assertFalse(report["training_started"])
        for value in ("Hvad er min pligt?", "fixture.xml", digest("Hvad er min pligt?")):
            self.assertNotIn(value,json.dumps(report))
        for a in study["rows"][0]["annotations"]:
            self.assertFalse(a["context_checked"])
            self.assertFalse(a["rights_checked"])
            self.assertEqual(a["dictionary_evidence"],[])

    def test_duplicate_and_blocked_passage(self):
        for variant in ("duplicate","blocked","changed","wrong_source"):
            sheet = self.sheet(["Dyd er et ord."])
            rows = sheet["works"][0]["passages"]
            if variant=="duplicate":
                rows.append(copy.deepcopy(rows[0]))
            elif variant=="blocked":
                rows[0]["risk"]="red"
            elif variant=="changed":
                rows[0]["item"]["text"]="Endret."
            else:
                rows[0]["item"]["source"]="speech"
            with self.assertRaises(ValueError):
                prepare(sheet)

    def test_summary_rejects_injected_gloss_and_changed_text(self):
        for field,value in (("contextual_meaning","fabricated"),("start",100),("decision","approved")):
            study=prepare(self.sheet(["Hvad?"]))
            study["rows"][0]["annotations"][0][field]=value
            with self.assertRaises(ValueError):
                summary(study)
        study=prepare(self.sheet(["Hvad?"]))
        study["rows"][0]["original_text"]="Hva?"
        with self.assertRaises(ValueError):
            summary(study)

    def test_no_match_and_distinct_counts(self):
        self.assertEqual(summary(prepare(self.sheet(["En blå bil."])))["passages"],0)
        report=summary(prepare(self.sheet(["Ære, ære og dyd."])))
        self.assertEqual(report["distinct_terms"],2)
        self.assertEqual(report["contextual_prompts"],3)
        self.assertEqual(len(QUESTIONS),29)

if __name__=="__main__":
    unittest.main()
