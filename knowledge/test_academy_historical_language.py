import copy
import json
import unittest
from academy_historical_language import prepare,prompts,summary
from pilot_quality_audit import digest


class HistoricalStudyTests(unittest.TestCase):
    def setUp(self):
        self.text="Hvad skulde han sige efter at de kom? Hvad mente han?"
        self.item=dict(source="literature",locator=["fiction.xml",1],
            text=self.text,sha256=digest(self.text),group="fixture",split="train")
        self.sheet=dict(format="aha-literature-review-worksheet-v1",archive_sha256="a"*64,
            works=[dict(path="fiction.xml",xml_sha256="b"*64,passages=[dict(item=self.item,risk="yellow")])])

    def test_exact_spans_and_pending_context(self):
        study=prepare(self.sheet)
        row=study["rows"][0]
        self.assertEqual(row["original_text"],self.text)
        self.assertEqual(row["source"]["passage_sha256"],digest(self.text))
        self.assertEqual(len(row["annotations"]),4)
        for a in row["annotations"]:
            self.assertEqual(self.text[a["start"]:a["end"]],a["original"])
            self.assertEqual(a["decision"],"pending")
            self.assertFalse(a["context_checked"])
            self.assertFalse(a["rights_checked"])
            self.assertEqual(a["contextual_meaning"],"")
        self.assertEqual(summary(study)["distinct_spelling_candidates"],3)

    def test_whole_word_and_unicode_offsets(self):
        text="Å se Hvad? Efterpå og efter. kundeord."
        rows=prompts(text)
        self.assertEqual([a["original"] for a in rows],["Hvad","efter"])
        self.assertTrue(all(text[a["start"]:a["end"]]==a["original"] for a in rows))

    def test_no_mutation_or_private_summary_details(self):
        before=copy.deepcopy(self.sheet)
        study=prepare(self.sheet)
        self.assertEqual(self.sheet,before)
        report=summary(study)
        self.assertEqual(report["reviewed_glosses"],0)
        self.assertEqual(report["training_approved"],0)
        for value in (self.text,"fiction.xml",self.item["sha256"]):
            self.assertNotIn(value,json.dumps(report))

    def test_invalid_or_duplicate_source_rejected(self):
        for patch in ({"risk":"red"},{"item":dict(self.item,text="Changed.")},
                      {"item":dict(self.item,source="speech")},{"item":dict(self.item,locator=["other.xml",1])}):
            sheet=copy.deepcopy(self.sheet)
            sheet["works"][0]["passages"][0].update(patch)
            with self.assertRaises(ValueError):
                prepare(sheet)
        self.sheet["works"][0]["passages"]*=2
        with self.assertRaises(ValueError):
            prepare(self.sheet)

    def test_no_unmarked_passage_admitted(self):
        text="Hva skulle han si etter at de kom?"
        self.item.update(text=text,sha256=digest(text))
        self.assertEqual(summary(prepare(self.sheet))["passages"],0)


if __name__=="__main__":
    unittest.main()
