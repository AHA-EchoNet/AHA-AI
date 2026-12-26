import copy, hashlib, json, unittest
from historygo_quiz import editorial_context_flags, quiz_editorial_scope, export
from source_review import prepare, approved_export
import test_historygo_quiz_canonical as canonical_fixture
from test_historygo_quiz_canonical import REV,PATH,REPO

def raw(doc):return json.dumps(doc,ensure_ascii=False).encode()
def accepted(uid="ku_by_one"):
    return dict(training_approved=True,redistribution_approved=True,public_content=True,
                canonical_fact_ids=[uid],group_id="test",rights="Synthetic fixture",reviewer="synthetic")

class EditorialQuizScopeTests(unittest.TestCase):
    def setUp(self):
        self.q=dict(id="q1",quiz_id="synthetic-quiz",categoryId="by",question="Hva kan vi undersøke?",
                    options=["Et kart","En lyd"],answer="Et kart",answerIndex=0,
                    knowledge="Et detaljkart kan vise bygninger og gater.",primary_knowledge_unit_id="ku_by_one",
                    knowledge_unit_ids=["ku_by_one"])
        self.doc=dict(sources={"story_source":"data/stories/example.json"},sets=[dict(set_id="s1",title="Fiktiv",questions=[self.q])])
    def pending(self):
        return prepare(raw(self.doc),"quiz_sets",REPO,REV,PATH)
    def test_delivery_marker_is_pending_and_recomputed_from_source(self):
        self.q["knowledge"]="I History Go beholder parken et eget besøkspunkt."
        p=self.pending()
        self.assertEqual(p["questions"]["q1"]["editorial_scope_review"]["question_flags"],["product_or_authoring_context"])
        # Strip metadata and forge apparent review; validated pinned bytes still hold.
        p["questions"]["q1"]=accepted()
        for fn in (export,approved_export):
            with self.assertRaisesRegex(ValueError,"delivery/editorial context"):
                fn(raw(self.doc),p)
    def test_question_delivery_context_not_just_explanation(self):
        self.q["question"]="Hvorfor er dette et viktig History Go-sted?"
        self.assertIn("product_or_authoring_context",quiz_editorial_scope(self.doc,"sets")["q1"])
        p=self.pending();p["questions"]["q1"]=accepted()
        with self.assertRaisesRegex(ValueError,"delivery/editorial context"):export(raw(self.doc),p)
    def test_story_alias_bound_to_local_story_not_generic_story_in_film(self):
        self.q.update(knowledge="Storyen beskriver hvordan rommet er organisert.",source=["story_source"])
        old=copy.deepcopy(self.doc)
        self.assertEqual(quiz_editorial_scope(self.doc,"sets")["q1"],["local_story_attribution_requires_factual_rewrite"])
        self.assertEqual(self.doc,old)
        # A film analysis may legitimately discuss story-level narration.
        self.q.update(knowledge="Storyen beskriver et tilbakeblikk i filmens fortelling.",
                      source=["https://example.test/film-analysis"])
        self.assertFalse(quiz_editorial_scope(self.doc,"sets"))
        p=self.pending();p["questions"]["q1"]=accepted()
        self.assertEqual(len(export(raw(self.doc),p)),1)
    def test_real_rule_using_player_is_not_automatically_an_instruction_hold(self):
        self.q.update(knowledge="Spilleren må stå utenfor streken før innkastet.",
                      source=["https://example.test/fictional-rule"])
        self.assertFalse(quiz_editorial_scope(self.doc,"sets"))
        p=self.pending();p["questions"]["q1"]=accepted()
        self.assertEqual(len(export(raw(self.doc),p)),1)
    def test_generator_rule_explicitly_not_factual_source(self):
        self.q["claim_basis"]="generator_rule"
        self.assertIn("generator_rule_not_factual_evidence",quiz_editorial_scope(self.doc,"sets")["q1"])
        p=self.pending();p["questions"]["q1"]=accepted()
        with self.assertRaisesRegex(ValueError,"delivery/editorial context"):export(raw(self.doc),p)
    def test_producer_rule_source_and_story_data_explicit(self):
        self.q.update(source=["manual_production_notes"])
        self.assertIn("generator_rule_not_factual_evidence",quiz_editorial_scope(self.doc,"sets")["q1"])
        self.q.update(source=["story_source"],question="Når ble instituttet grunnlagt ifølge story-data?")
        self.assertIn("local_story_attribution_requires_factual_rewrite",quiz_editorial_scope(self.doc,"sets")["q1"])
    def test_card_alias_same_guard(self):
        self.q.update(number=1,knowledge="Storyens next_scene peker mot en gåtur.")
        self.doc={"cards":[{"card_id":"c1","title":"Fiktiv","questions":[self.q]}]}
        p=prepare(raw(self.doc),"quiz_cards",REPO,REV,"data/quizcards/demo.json")
        self.assertIn("editorial_scope_review",p["questions"]["c1:1"])
        p["questions"]["c1:1"]=accepted()
        with self.assertRaisesRegex(ValueError,"delivery/editorial context"):export(raw(self.doc),p)
    def test_multiple_flags_preserved_and_no_truth_inference(self):
        flags=editorial_context_flags("I History Go kan en observasjon beskrives, men funksjon må kildebelegges.")
        self.assertEqual(flags,["product_or_authoring_context","explicit_unresolved_editorial_note"])
        self.assertEqual(editorial_context_flags("Kildene viser at en bygning ble ombygd."),[])

class CanonicalEditorialScopeTests(unittest.TestCase):
    def test_reviewed_parent_held_when_question_polished(self):
        setup=canonical_fixture.CanonicalQuizPreflightTests()
        setup.setUp()
        try:
            setup.by["units"][0].update(canonical_claim="Storyen beskriver en historisk gate.",
                      sources=[{"title":"data/stories/example.json","source_type":"reference","claim_basis":"safe_story_data"}])
            result=setup.prepare(setup.snapshot())
            first=result["questions"]["local-1"]["canonical_identity"]
            self.assertEqual(first["hold_reasons"],["canonical_claim_delivery_context_requires_editorial_review"])
            self.assertEqual(first["editorial_scope_review"]["unit_flags"],{"ku_by_one":["local_story_attribution_requires_factual_rewrite"]})
            self.assertFalse(first["editorial_scope_review"]["academic_import_approved"])
            self.assertEqual(result["questions"]["local-2"]["canonical_identity"]["identity_status"],"ready_for_factual_review")
            self.assertEqual(first["source_knowledge_unit_ids"],["ku_by_one"])
        finally:setup.tmp.cleanup()

if __name__=="__main__":unittest.main()
