import tempfile
import unittest
from pathlib import Path

from evaluate import normalized, answer_line, text_metrics, assess, load_exam
from freeze_corpus import freeze

DEMO = Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


class EvaluationTests(unittest.TestCase):
    def test_norwegian_normalization(self):
        self.assertEqual(normalized("  ÅR 1900. "), "år 1900")

    def test_answer_line(self):
        self.assertEqual(answer_line(" 1900\nForklaring: Tekst"),"1900")
        self.assertEqual(answer_line("1900 Forklaring: Tekst"),"1900")

    def test_no_answer_or_context_in_prompt(self):
        row={"id":"q","qa":{"question":"Når?", "answer":"1900","explanation":"Hemmelig"}}
        def predict(prompt):
            self.assertEqual(prompt,"Spørsmål: Når?\nSvar:")
            return {"continuation":" 1900.","valid_utf8":True}
        self.assertEqual(assess([row],predict)["exact_match_rate"],1)

    def test_wrong_answer_not_substring_match(self):
        row={"id":"q","qa":{"question":"Når?", "answer":"1900"}}
        self.assertEqual(assess([row],lambda p:{"continuation":"ikke 1900","valid_utf8":True})["correct"],0)

    def test_repetition(self):
        sample={"continuation":"hei hei hei hei hei","valid_utf8":True}
        self.assertGreater(text_metrics(sample)["repeated_trigram_fraction"],0)

    def test_exam_binding_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"corpus"
            m=freeze([DEMO],root,demo=True)
            rows=load_exam(root,m["corpus_id"],"demo")
            self.assertTrue(rows)
            with self.assertRaises(ValueError):
                load_exam(root,"0"*64,"demo")
            with (root/"evaluation"/"exam.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError,"checksum"):
                load_exam(root,m["corpus_id"],"demo")


if __name__=="__main__":
    unittest.main()
