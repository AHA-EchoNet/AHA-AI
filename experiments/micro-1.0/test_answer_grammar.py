import unittest
from aha_tokenizer import Tokenizer, BOS, EOS, PAD
from knowledge import quiz_prompt
from answer_grammar import answer_window, compare

class AnswerTests(unittest.TestCase):
    def fixture(self):
        return {"kind":"quiz","id":"grammar:test:0","qa":{
            "question":"Bøy «rød».","answer":"rødt","explanation":"Ikke med i målet."}}

    def test_exact_prompt_and_answer_mask(self):
        row=self.fixture()
        tok=Tokenizer([])
        p=[BOS]+tok.encode(quiz_prompt(row["qa"]["question"]))
        ans=tok.encode(" rødt")+[EOS]
        x,y=answer_window(row,tok,128)
        self.assertEqual(x[:len(p)],p)
        self.assertEqual(y[:len(p)-1],[PAD]*(len(p)-1))
        self.assertEqual(y[len(p)-1:len(p)-1+len(ans)],ans)
        self.assertTrue(all(v==PAD for v in y[len(p)-1+len(ans):]))
        self.assertEqual(len(x),len(y))

    def test_reject_overlong_or_wrong_source(self):
        tok=Tokenizer([])
        with self.assertRaises(ValueError):
            answer_window(self.fixture(),tok,4)
        row=self.fixture();row["id"]="other:0"
        with self.assertRaises(ValueError):
            answer_window(row,tok,128)

    def test_comparison_same_validation(self):
        baseline={"corpus_id":"x","mode":"demo","split":"validation","questions":2,
                  "correct":0,"skills":{"test":{"questions":2,"correct":0}}}
        other={**baseline,"correct":1,"skills":{"test":{"questions":2,"correct":1}}}
        self.assertEqual(compare(baseline,{"grammar_validation":other})["delta_correct"],1)
        with self.assertRaises(ValueError):
            compare(baseline,{"grammar_validation":{**other,"corpus_id":"y"}})
