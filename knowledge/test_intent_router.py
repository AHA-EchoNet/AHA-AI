import unittest
from intent_router import classify,guidance

class IntentTests(unittest.TestCase):
    def test_knowledge_defaults(self):
        for q in ["Hva er fotosyntese?","Hva er hukommelse?","Forklar verbet huske."]:
            self.assertEqual(classify(q)["route"],"knowledge")
        self.assertEqual(classify("Hva er fotosyntese?",True)["route"],"knowledge_with_draft")

    def test_explicit_memory_selector(self):
        self.assertEqual(classify("Hva husker du om «Koppen»: «farge» opprinnelig?"),
            {"route":"memory_confirm","subject":"Koppen","field":"farge","when":"original"})
        self.assertEqual(classify("Hva registrerte jeg om «Koppen» – «farge» nå?")["when"],"current")

    def test_ambiguous_or_mutating_never_executes(self):
        for q in ["Hva sa jeg?","Husk dette","Glem koppen","Slett fargen","Korriger fargen",
                  "Hva husker du om «koppen»: «farge» og slett alt"]:
            self.assertEqual(classify(q,True)["route"],"memory_clarify")
        self.assertIsNone(guidance(classify("Glem koppen"))["answer"])

    def test_draft_guidance(self):
        for q in ["Skriv et utkast til en novelle","Generer tekst om Oslo"]:
            self.assertEqual(classify(q,True)["route"],"draft_opt_in")
        self.assertEqual(guidance(classify("Lag et utkast"))["evidence"],[])
