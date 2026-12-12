import random
import unittest
from collections import Counter
from dialectical_language_pretrain import sample,FAMILIES,windows
from dialectical_language_corpus import passage_rows,family
from knowledge import normalize,split_for
from aha_tokenizer import BOS,EOS

class Tokenizer:
    def encode(self,s,boundaries=False):
        ids=list(s.encode())
        return [BOS]+ids+[EOS] if boundaries else ids

class LanguageTests(unittest.TestCase):
    def test_passage_groups_and_splits(self):
        rows=list(passage_rows())
        self.assertEqual(len(rows),72)
        self.assertEqual(Counter(split_for(r["group_id"]) for r in rows),{"train":48,"validation":12,"test":12})
        for i in range(0,len(rows),3):
            self.assertEqual(len({r["group_id"] for r in rows[i:i+3]}),1)
            self.assertEqual(len({normalize(r)["fingerprint"] for r in rows[i:i+3]}),3)
        self.assertTrue(all(family(r)=="passage" for r in rows))
    def test_balanced_sampling_and_equal_steps(self):
        data={f:[f] for f in FAMILIES}
        rng=random.Random(42)
        counts=Counter()
        for step in range(400):
            items,names=sample(rng,data,"mixed",step)
            self.assertEqual(items,names)
            self.assertEqual(len(items),4)
            counts.update(names)
        self.assertEqual(counts,{f:320 for f in FAMILIES})
        self.assertEqual(sample(rng,data,"demo",0)[1],["demo"]*4)
    def test_document_boundaries_and_no_truncation(self):
        row=normalize(next(passage_rows()))
        with self.assertRaisesRegex(ValueError,"no truncation"):
            windows([row],Tokenizer(),16)
        w=windows([row],Tokenizer(),2048)["passage"][0]
        self.assertEqual(w[0][0],BOS)
        self.assertEqual(w[1][-1],EOS)
        self.assertEqual(len(w[0]),len(w[1]))
if __name__=="__main__":
    unittest.main()
