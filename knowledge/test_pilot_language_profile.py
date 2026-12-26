import json
import unittest

from pilot_language_profile import profile, summarize


class LanguageProfileTests(unittest.TestCase):
    def test_source_register_is_hint(self):
        for source, expected in (("speech", "spoken"), ("literature", "literary"),
                                 ("municipal", "administrative"), ("other", "unknown")):
            with self.subTest(source=source):
                p = profile("Dette er en setning.", source, "nb")
                self.assertEqual(p["register_hint"], expected)
                self.assertFalse(p["grammar_verified"])

    def test_historical_spelling_not_corrected(self):
        p = profile("Thi han kunde ikke gaa efter dem.", "literature", "nb")
        self.assertIn("historical_spelling_context", p["review_prompts"])
        self.assertEqual(p["metrics"]["historical_markers"], 3)
        self.assertNotIn("Thi", json.dumps(p))

    def test_language_variety_not_error(self):
        p = profile("Eg veit ikkje kva det er.", "literature", "nb")
        self.assertIn("language_variety_review", p["review_prompts"])
        self.assertFalse(p["language_verified"])

    def test_spoken_filler(self):
        p = profile("Eh, jeg tenkte at vi kunne gå.", "speech", "nb")
        self.assertIn("transcription_context", p["review_prompts"])

    def test_literary_filler(self):
        p = profile("«Eh, jeg vet ikke», sa hun.", "literature", "nb")
        self.assertIn("quoted_speech_context", p["review_prompts"])
        self.assertIn("dialogue_context", p["review_prompts"])

    def test_repetition_is_contextual(self):
        p = profile("Nei nei, det vil jeg ikke.", "literature", "nb")
        self.assertEqual(p["metrics"]["immediate_repetitions"], 1)
        self.assertIn("repetition_context", p["review_prompts"])

    def test_closing_quote_not_fragment(self):
        p = profile("«Det er sant!»", "literature", "nb")
        self.assertNotIn("possible_fragment_context", p["review_prompts"])

    def test_fragment(self):
        p = profile("Da vi gikk over broen", "speech", "nb")
        self.assertIn("possible_fragment_context", p["review_prompts"])

    def test_administrative_readability(self):
        t = " ".join(["Ord"] * 35) + "."
        self.assertIn("administrative_readability_review",
                      profile(t, "municipal", "nb")["review_prompts"])
        self.assertNotIn("administrative_readability_review",
                         profile(t, "literature", "nb")["review_prompts"])

    def test_metadata_aliases(self):
        for hint in ("nb", "nb-NO", "nob"):
            self.assertNotIn("language_metadata_unconfirmed",
                             profile("En tekst.", "speech", hint)["review_prompts"])
        self.assertIn("language_metadata_unconfirmed",
                      profile("En tekst.", "speech", "und")["review_prompts"])

    def test_connectives_and_admin_words(self):
        p = profile("Utvalget foreslår et vedtak fordi saken haster.", "municipal", "nb")
        self.assertEqual(p["metrics"]["administrative_markers"], 2)
        self.assertEqual(p["metrics"]["connective_markers"], 1)

    def test_unicode_normalization(self):
        self.assertEqual(profile("Nå går vi.", "speech", "nb"),
                         profile("Na\u030a ga\u030ar vi.", "speech", "nb"))

    def test_empty_input(self):
        p = profile(None, "speech", None)
        self.assertEqual(p["metrics"]["word_count"], 0)
        self.assertNotIn("possible_fragment_context", p["review_prompts"])

    def test_aggregate_only(self):
        rows = [profile("En særskilt prøve med fiktivtekst.", "speech", "nb"),
                profile("Eg veit ikkje.", "literature", "nn")]
        result = summarize(rows)
        self.assertEqual(result["registers"], {"literary": 1, "spoken": 1})
        self.assertEqual(result["metrics"]["word_count"], 8)
        self.assertNotIn("fiktivtekst", json.dumps(result))
        self.assertFalse(result["language_verified"])

    def test_large_batch(self):
        result = summarize(profile("En syntetisk setning.", "municipal", "nb")
                           for _ in range(10000))
        self.assertEqual(result["registers"]["administrative"], 10000)
        self.assertEqual(result["metrics"]["word_count"], 30000)
