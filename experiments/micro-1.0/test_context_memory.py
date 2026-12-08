import unittest
from aha_tokenizer import learn
from knowledge import normalize
from norwegian_context import records
from knowledge import split_for
from context_memory import prompt_ids, paired, window, BLOCK, CLIPPED
from aha_tokenizer import PAD

class ContextMemoryTests(unittest.TestCase):
    def test_full_and_clipped_contrast(self):
        rows=[normalize(r) for r in records() if split_for(r["group_id"])=="train"]
        tok=learn([r["text"] for r in rows],512)
        groups=paired(rows,tok)
        self.assertEqual(len(groups),36)
        for pair in groups.values():
            a,b=[prompt_ids(r,tok) for r in pair]
            self.assertNotEqual(a,b)
            self.assertEqual(a[-CLIPPED:],b[-CLIPPED:])
            x,y=window(pair[0],tok)
            self.assertEqual(len(x),BLOCK)
            self.assertEqual(len(y),BLOCK)
            self.assertTrue(all(t==PAD for t in y[:len(a)-1]))
