import unittest
from dialectical_synthesis import training_cases,answer_window,prompt_for,target_text,FIELDS,CONTRIBUTE
from aha_tokenizer import BOS,EOS,PAD

class Tokenizer:
    def encode(self,s): return list(s.encode())

class SynthesisTests(unittest.TestCase):
    def test_balanced_authored_examples_and_exact_quotes(self):
        rows=training_cases([])
        self.assertEqual(len(rows),12)
        self.assertEqual(sum(r["decision"]["relation"] in CONTRIBUTE for r in rows),6)
        for r in rows:
            self.assertEqual(set(r["decision"]),set(FIELDS))
    def test_training_overlap_rejected(self):
        rows=training_cases([])
        with self.assertRaisesRegex(ValueError,"Repeated"):
            training_cases([rows[0]["input"]])
    def test_answer_only_mask_and_eos(self):
        row=training_cases([])[0]
        tok=Tokenizer()
        x,y=answer_window(row,tok,2048)
        prompt=[BOS]+tok.encode(prompt_for(row["input"]))
        answer=tok.encode(target_text(row["decision"]))+[EOS]
        self.assertEqual(x,prompt+answer[:-1])
        self.assertEqual(y,[PAD]*(len(prompt)-1)+answer)
        self.assertEqual(len(x),len(y))
        self.assertNotIn(row["decision"]["contribution"],prompt_for(row["input"]))
    def test_no_context_truncation_and_no_labels(self):
        row=training_cases([])[0]
        with self.assertRaisesRegex(ValueError,"no truncation"):
            answer_window(row,Tokenizer(),16)
        with self.assertRaises(ValueError):
            prompt_for({**row["input"],"expected":"contribution"})
if __name__=="__main__":
    unittest.main()
