import json
import unittest
from academy_orthography_review import orthography,summarize


class OrthographyTests(unittest.TestCase):
    def test_distinct_historical_nynorsk_and_bokmal_routes(self):
        cases=[("Han sagde at jeg skulde følge efter, og hvad vilde det betyde?","missing","historical_spelling_review"),
               ("Det er ikkje noko ein kan gjere utan å vite kva det gjeld.","missing","nynorsk_review"),
               ("Hva skulle jeg gjøre etter at de gikk?","missing","bokmal_signals_metadata_unconfirmed"),
               ("Hva skulle jeg gjøre etter at de gikk?","nb","bokmal_metadata_and_signals_review"),
               ("Dokker veitj at det går bra.","nb","dialect_review")]
        for text,hint,route in cases:
            r=orthography(text,hint)
            self.assertEqual(r["route"],route)
            self.assertFalse(r["language_verified"])
            self.assertFalse(r["training_approved"])
            self.assertFalse(r["text_modified"])

    def test_mixed_and_opposing_signals_not_promoted(self):
        for text in ("Hvad skulde han gjøre etter at jeg også kom?",
                     "Hva skulle jeg si om ordet ikkje?"):
            self.assertEqual(orthography(text,"nb")["route"],"mixed_signals_review")

    def test_repetition_and_substrings_do_not_create_distinct_evidence(self):
        for text in ("Hva hva hva hva.", "Etterpå skullede megler ikkeord."):
            self.assertEqual(orthography(text,"nb")["route"],"insufficient_signals_review")

    def test_unicode_and_case(self):
        a=orthography("Også skulle de gå.","nb")
        b=orthography("OGSA\u030A SKULLE de gå.","nb")
        self.assertEqual(a,b)

    def test_aggregate_only_and_no_approval(self):
        text="Hva skulle jeg gjøre med Fiktivperson?"
        r=summarize([orthography(text,"missing"),orthography(text,"nb")])
        self.assertEqual(r["passages"],2)
        self.assertEqual(r["training_approved"],0)
        self.assertFalse(r["language_verified"])
        self.assertNotIn("Fiktivperson",json.dumps(r))
        self.assertNotIn(text,json.dumps(r))

    def test_blank_text_blocked(self):
        for text in ("", " ",None):
            with self.assertRaises(ValueError):
                orthography(text,"nb")


if __name__=="__main__":
    unittest.main()
