import unittest
from historygo_quiz import answer_fragment_requires_context
class FragmentTests(unittest.TestCase):
 def test_exact_original_shapes(self):
  for q,a in [('Hvem talte ved avdukingen?','Bjørnstjerne Bjørnson'),('Hvem vedtar statsbudsjettet?','Stortinget'),('Hvor mange jentelag deltok?','Åtte'),('Hvem kontrollerer Stortinget parlamentarisk?','Regjeringen'),('Når ble monumentet avduket?','7. september 1875'),('I hvilken bygning holder museet til?','Lunds hus'),('Hvem laget monumentet?','Brynjulf Bergslien')]:
   self.assertTrue(answer_fragment_requires_context({'canonical_claim':a+'.'},{'answer':a,'question':q}))
 def test_independent_claims_and_other_delivery_types_unchanged(self):
  for q,a,c in [('Hvem talte?','Bjørnstjerne Bjørnson','Bjørnstjerne Bjørnson talte ved monumentets avduking.'),('Når ble parken åpnet?','1904','Den gamle delen av parken åpnet i 1904.'),('Hvilken institusjon ligger her?','Stortinget utøver lovgivende myndighet.','Stortinget utøver lovgivende myndighet.'),('Hva betyr konstitusjonelt monarki?','Monarkens rolle er avgrenset av Grunnloven og demokratiet','Monarkens rolle er avgrenset av Grunnloven og demokratiet'),('Hva kalles fuglen?','Granmeis','Granmeis')]:
   self.assertFalse(answer_fragment_requires_context({'canonical_claim':c},{'answer':a,'question':q}))


import copy
from historygo_quiz import export
from source_review import prepare
import test_historygo_quiz_canonical as fixture
from test_historygo_quiz_canonical import REPO,REV,PATH

class FragmentIntegrationTests(unittest.TestCase):
 def test_source_fragment_hold_is_recomputed_and_no_id_mutated(self):
  f=fixture.CanonicalQuizPreflightTests();f.setUp();self.addCleanup(f.tmp.cleanup)
  q=f.quiz["sets"][0]["questions"][0]
  q.update(question="Hvem vedtar statsbudsjettet?",options=["Stortinget","Regjeringen"],answer="Stortinget",knowledge="Stortinget")
  f.by["units"][0]["canonical_claim"]="Stortinget."
  original=copy.deepcopy(f.quiz)
  reviewed=f.prepare(f.snapshot())
  hold=reviewed["questions"]["local-1"]["canonical_identity"]
  self.assertEqual(hold["identity_status"],"hold")
  self.assertIn("canonical_answer_fragment_requires_question_context",hold["hold_reasons"])
  self.assertIn("quiz_delivery_context_requires_editorial_review",hold["hold_reasons"])
  self.assertEqual(hold["answer_fragment_review"],{"unit_ids":["ku_by_one"],"academic_import_approved":False})
  self.assertEqual(hold["source_knowledge_unit_ids"],["ku_by_one"])
  self.assertFalse(reviewed["questions"]["local-1"]["training_approved"])
  self.assertEqual(f.quiz,original)
  # A fake approval in an otherwise non-canonical review cannot hide the raw fragment.
  simple=prepare(f.quizraw,"quiz_sets",REPO,REV,PATH)
  simple["questions"]={"local-1":dict(training_approved=True,redistribution_approved=True,public_content=True,
     canonical_fact_ids=["ku_by_one"],group_id="synthetic",rights="test",reviewer="test")}
  with self.assertRaisesRegex(ValueError,"delivery/editorial context"): export(f.quizraw,simple)
 def test_polished_question_explanation_does_not_approve_old_canonical_fragment(self):
  f=fixture.CanonicalQuizPreflightTests();f.setUp();self.addCleanup(f.tmp.cleanup)
  q=f.quiz["sets"][0]["questions"][0]
  q.update(question="Hvilken institusjon ligger øst for plassen?",options=["Stortinget","Regjeringen"],answer="Stortinget",
           knowledge="Stortingets bygning ligger øst for den angitte plassen.")
  f.by["units"][0]["canonical_claim"]="Stortinget"
  r=f.prepare(f.snapshot())
  h=r["questions"]["local-1"]["canonical_identity"]
  self.assertEqual(h["hold_reasons"],["canonical_answer_fragment_requires_question_context"])
  self.assertEqual(r["questions"]["local-2"]["canonical_identity"]["identity_status"],"ready_for_factual_review")
  # Once the actual pinned unit is also clarified, this hold disappears, but
  # it is still only ready for external factual review, not training.
  f.by["units"][0]["canonical_claim"]=q["knowledge"]
  r=f.prepare(f.snapshot())
  self.assertEqual(r["questions"]["local-1"]["canonical_identity"]["identity_status"],"ready_for_factual_review")
  self.assertFalse(r["questions"]["local-1"]["training_approved"])
