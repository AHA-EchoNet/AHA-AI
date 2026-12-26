import copy
import unittest
from historygo_quiz_pair import audit_pair

PATH="data/quiz/historie/demo_sets.json"


class QuizPairTests(unittest.TestCase):
    def setUp(self):
        q=dict(id="q1",question="Fiktivt spørsmål?",options=["A","B","C"],answer="B",
               answerIndex=1,knowledge="Fiktiv forklaring",primary_knowledge_unit_id="unit1")
        self.full=dict(targetId="demo",categoryId="historie",sets=[
            dict(set_id="s",title="Fixture",questions=[q])])
        self.cards=dict(categoryId="historie",cards=[dict(card_id="c",targetId="demo",
            sourceFile=PATH,questions=[dict(number=1,sourceQuestionId="q1",
                question=q["question"],options=["C","A","B"],answer="B",answerIndex=2)])])

    def audit(self):
        return audit_pair(self.full,self.cards,full_path=PATH)

    def test_reordered_options_resolve_to_same_question(self):
        r=self.audit()
        self.assertEqual(r["matching"],1)
        self.assertEqual(r["missing_card_context"],1)
        self.assertEqual(r["duplicate_training_rows_created"],0)
        self.assertFalse(r["factual_accuracy_verified"])

    def test_missing_and_conflicting_questions(self):
        q=self.cards["cards"][0]["questions"][0]
        q["sourceQuestionId"]="unknown"
        self.assertEqual(self.audit()["unresolved"],1)
        q["sourceQuestionId"]="q1"
        q["question"]="Changed question?"
        self.assertEqual(self.audit()["conflicting"],1)

    def test_conflicting_embedded_explanation_and_unit(self):
        q=self.cards["cards"][0]["questions"][0]
        q["knowledge"]="Other explanation"
        self.assertEqual(self.audit()["conflicting"],1)
        q.pop("knowledge")
        q["primary_knowledge_unit_id"]="other"
        self.assertEqual(self.audit()["conflicting"],1)

    def test_mismatched_card_target_or_source_rejected(self):
        c=self.cards["cards"][0]
        c["targetId"]="other"
        with self.assertRaises(ValueError):
            self.audit()
        c["targetId"]="demo"
        c["sourceFile"]="data/quiz/other.json"
        with self.assertRaises(ValueError):
            self.audit()

    def test_duplicate_card_reference_counted_not_exported(self):
        q=copy.deepcopy(self.cards["cards"][0]["questions"][0])
        q["number"]=2
        self.cards["cards"][0]["questions"].append(q)
        r=self.audit()
        self.assertEqual(r["matching"],2)
        self.assertEqual(r["unique_full_references"],1)
        self.assertEqual(r["repeated_card_reference"],1)


if __name__=="__main__":
    unittest.main()
