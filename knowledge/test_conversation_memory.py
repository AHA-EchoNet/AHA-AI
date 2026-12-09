import unittest
from conversation_memory import ConversationMemory, MAX_EVENTS

class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.m=ConversationMemory()

    def test_confirmation_required(self):
        with self.assertRaises(ValueError):
            self.m.remember("koppen","farge","rød","Koppen er rød.")
        self.assertEqual(self.m.recall("koppen","farge")["status"],"not_found")

    def test_correction_needs_explicit_replace(self):
        self.m.remember("Koppen","Farge","rød","Koppen er rød.",confirmed=True)
        result=self.m.remember("koppen","farge","blå","Koppen er blå.",confirmed=True)
        self.assertEqual(result["status"],"needs_confirmation")
        self.assertEqual(self.m.recall("koppen","farge")["value"],"rød")
        self.m.remember("koppen","farge","blå","Jeg retter: blå.",confirmed=True,replace=True)
        self.assertEqual(self.m.recall("koppen","farge")["value"],"blå")
        self.assertEqual(self.m.recall("koppen","farge","original")["value"],"rød")
        self.assertTrue(self.m.recall("koppen","farge","original")["superseded"])
        self.assertEqual(self.m.history("koppen","farge")[1]["previous_turn"],1)

    def test_separate_subjects_and_sessions(self):
        self.m.remember("Ada","farge","rød","Ada: rød.",confirmed=True)
        self.m.remember("Nora","farge","blå","Nora: blå.",confirmed=True)
        self.assertEqual(self.m.recall("Ada","farge")["value"],"rød")
        self.assertEqual(self.m.recall("Nora","farge")["value"],"blå")
        self.assertEqual(ConversationMemory().recall("Ada","farge")["status"],"not_found")

    def test_forget_removes_history(self):
        self.m.remember("koppen","farge","rød","rød",confirmed=True)
        self.m.remember("koppen","farge","blå","blå",confirmed=True,replace=True)
        self.assertEqual(self.m.forget("koppen","farge")["entries"],2)
        self.assertEqual(self.m.history("koppen","farge"),[])
        self.assertIsNone(self.m.recall("koppen","farge","original")["value"])

    def test_duplicate_and_bad_excerpt(self):
        self.m.remember("Ada","farge","rød","rød",confirmed=True)
        self.assertEqual(self.m.remember("Ada","farge","rød","rød",confirmed=True)["status"],"unchanged")
        with self.assertRaises(ValueError):
            self.m.remember("Ada","farge","blå","rød",confirmed=True,replace=True)
        self.assertEqual(len(self.m.history("Ada","farge")),1)

    def test_capacity_and_clear(self):
        for i in range(MAX_EVENTS):
            self.m.remember(str(i),"farge","rød","rød",confirmed=True)
        self.assertEqual(self.m.remember("extra","farge","rød","rød",confirmed=True)["status"],"capacity_reached")
        self.m.clear()
        self.assertIsNone(self.m.recall("0","farge")["value"])
        self.assertEqual(self.m.remember("extra","farge","rød","rød",confirmed=True)["turn"],1)
