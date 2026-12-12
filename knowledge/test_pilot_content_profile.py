import json
import unittest

from pilot_content_profile import content_profile, summarize_content


class ContentProfileTests(unittest.TestCase):
    def test_topic_candidate(self):
        p = content_profile("Skogen og fjell er en del av vår natur.", "literature")
        self.assertEqual(p["primary_topic"], "nature_environment")
        self.assertEqual(p["topic_signal_counts"], {"nature_environment": 3})
        self.assertFalse(p["topic_verified"])

    def test_no_topic_from_source_alone(self):
        p = content_profile("Dette er en setning uten tydelig tema.", "municipal")
        self.assertEqual(p["topic_status"], "unclassified")
        self.assertIsNone(p["primary_topic"])

    def test_repeated_single_word_not_evidence(self):
        p = content_profile("Skog skog skog skog.", "literature")
        self.assertEqual(p["topic_candidates"], [])

    def test_tie_abstains(self):
        p = content_profile("Skog og fjell. Skole og elever.", "literature")
        self.assertEqual(p["topic_status"], "ambiguous")
        self.assertIsNone(p["primary_topic"])
        self.assertEqual(p["topic_candidates"], ["education_knowledge", "nature_environment"])

    def test_multiple_topics_distinct_leader(self):
        p = content_profile("Skog og fjell og natur. Skole og elever.", "literature")
        self.assertEqual(p["primary_topic"], "nature_environment")
        self.assertEqual(len(p["topic_candidates"]), 2)

    def test_case_and_unicode(self):
        self.assertEqual(content_profile("LØNN og arbeid.", "speech"),
                         content_profile("lønn og arbeid.", "speech"))
        self.assertEqual(content_profile("Budsjett og økonomi.", "municipal")["primary_topic"],
                         "work_economy")

    def test_dialogue_signal(self):
        p = content_profile("«Vi kommer i morgen», sa hun.", "literature")
        self.assertIn("dialogue", p["genre_signals"])
        self.assertFalse(p["genre_verified"])

    def test_narrative_signal(self):
        p = content_profile("Plutselig kom hun hjem. Senere gikk hun ut.", "literature")
        self.assertIn("narrative", p["genre_signals"])

    def test_argument_signal(self):
        p = content_profile("Vi må vente fordi det regner. Derfor blir vi her.", "speech")
        self.assertIn("argumentative", p["genre_signals"])

    def test_procedure_signal(self):
        p = content_profile("Først leser du teksten. Til slutt skriver du et svar.", "speech")
        self.assertIn("procedural", p["genre_signals"])

    def test_administrative_signal_needs_evidence(self):
        p = content_profile("Kommunestyret fatter vedtak.", "municipal")
        self.assertIn("administrative", p["genre_signals"])
        self.assertNotIn("administrative", content_profile("Hei på deg.", "municipal")["genre_signals"])

    def test_short_text_no_lix(self):
        c = content_profile("Dette er en kort tekst.", "speech")["complexity"]
        self.assertEqual(c["word_count"], 5)
        self.assertEqual(c["band"], "insufficient")
        self.assertIsNone(c["lix_estimate"])

    def test_abbreviation_and_decimal(self):
        c = content_profile("Vi møtes kl. 12.30 i dag. Det passer fint.", "speech")["complexity"]
        self.assertEqual(c["sentence_end_estimate"], 2)

    def test_incomplete_text_no_lix(self):
        text = " ".join(["ord"] * 40) + ". " + " ".join(["ord"] * 40)
        self.assertIsNone(content_profile(text, "literature")["complexity"]["lix_estimate"])

    def test_lix_descriptive_not_proficiency(self):
        text = (" ".join(["ord"] * 20) + ". ") * 2
        p = content_profile(text, "literature")
        self.assertEqual(p["complexity"]["lix_estimate"], 20.0)
        self.assertEqual(p["complexity"]["band"], "lower")
        self.assertFalse(p["proficiency_verified"])
        p = content_profile((" ".join(["langtord"] * 20) + ". ") * 2, "literature")
        self.assertEqual(p["complexity"]["lix_estimate"], 120.0)
        self.assertEqual(p["complexity"]["band"], "higher")

    def test_empty_text(self):
        p = content_profile(None, "unknown")
        self.assertEqual(p["topic_status"], "unclassified")
        self.assertEqual(p["complexity"]["band"], "insufficient")

    def test_summary_preserves_uncertainty(self):
        rows = [content_profile("Skog og fjell. Skole og elever.", "literature"),
                content_profile("Lønn og arbeid.", "speech"),
                content_profile("FIKTIV_HEMMELIG_SENTINEL", "speech")]
        s = summarize_content(rows)
        self.assertEqual(s["total"], 3)
        self.assertEqual(s["topic_status"], {"ambiguous": 1, "candidate": 1, "unclassified": 1})
        self.assertEqual(s["primary_topics"], {"none": 2, "work_economy": 1})
        self.assertNotIn("HEMMELIG", json.dumps(rows))
        self.assertNotIn("HEMMELIG", json.dumps(s))

    def test_large_synthetic_batch(self):
        s = summarize_content(content_profile("Skog og fjell.", "literature")
                              for _ in range(10000))
        self.assertEqual(s["total"], 10000)
        self.assertEqual(s["primary_topics"], {"nature_environment": 10000})
