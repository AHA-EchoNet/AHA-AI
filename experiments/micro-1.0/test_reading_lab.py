import unittest
from reading_lab import read
from reference_grammar import cases

class ReadingLabTests(unittest.TestCase):
    def test_all_reference_cases(self):
        for row in cases("test"):
            r=read({"mode":"reference","source":row.source,"question":row.question})
            self.assertEqual(r["status"],"reference_candidate" if row.gold else "unresolved")
            self.assertFalse(r["truth_verified"])
            self.assertFalse(r["model_called"])
            if r["answer"] is not None:
                e=r["evidence"][0]
                self.assertEqual(e["quote"],row.source[slice(*e["span"])])

    def test_action_with_evidence(self):
        r=read({"mode":"annotated_action","source":"[p:Ada] fant [o:boken]. [p:Jon] tok [o:koppen].","question":"Hvem fant?"})
        self.assertEqual(r["answer"],"Ada")
        self.assertEqual(r["evidence"],[{"quote":"Ada fant boken.","kind":"annotation_stripped_quote"}])

    def test_no_guess(self):
        for source,question,status in [
            ("[p:Ada] fant [o:boken]. [p:Jon] fant [o:koppen].","Hvem fant?","ambiguous"),
            ("[p:Ada] fant [o:boken]. [p:Jon] tok [o:koppen].","Hvem løftet?","not_in_source"),
            ("Ada fant boken.","Hvem fant?","unsupported")]:
            r=read({"mode":"annotated_action","source":source,"question":question})
            self.assertEqual(r["status"],status)
            self.assertIsNone(r["answer"])

    def test_request_restrictions(self):
        for data in [{},{"mode":"reference","source":"a","question":"b","session":"secret"},
                     {"mode":"reference","source":"x"*3001,"question":"b"},
                     {"mode":[],"source":"a","question":"b"}]:
            with self.assertRaises(ValueError):
                read(data)
