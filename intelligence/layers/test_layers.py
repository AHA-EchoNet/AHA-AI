import unittest
from layers.run import training,novel,rule,prompt,WORDS,VERBS


class LayerTests(unittest.TestCase):
    def test_shift(self):
        self.assertFalse(set(WORDS.values())&set(VERBS))
        for r in training():
            changed=novel(r)
            self.assertEqual(rule(changed),r[-1])
            self.assertNotEqual(r[2],changed[2])

    def test_control(self):
        rows=training()
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(prompt(a,"empty"),prompt(b,"empty"))
            self.assertNotEqual(prompt(a,"sentence"),prompt(b,"sentence"))
