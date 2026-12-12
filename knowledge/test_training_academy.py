import json
import tempfile
import unittest
from pathlib import Path
from freeze_corpus import freeze
from knowledge import split_for,normalize
from training_academy import make_briefs,approved_rows,export,TASKS

class AcademyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        rows=[]
        for split in ("train","validation","test"):
            group=next(f"academy-test-{split}-{i}" for i in range(1000) if split_for(f"academy-test-{split}-{i}")==split)
            rows.append({"id":split,"kind":"writing","title":"Fiktiv prøve "+split,"language":"nb",
              "group_id":group,"approved":True,"public_content":True,"canonical_fact_ids":["synthetic:"+split],
              "source":{"url":"https://example.invalid/academy","revision":"demo","rights":"Synthetic fixture","reviewer":"Fixture"},
              "content":{"text":"I en fiktiv øvelse observerte deltakerne ulike resultater. Årsaken ble ikke isolert i forsøket. "+split}})
        self.source=self.root/"input.jsonl"
        self.source.write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
        self.corpus=self.root/"corpus";freeze([self.source],self.corpus,demo=True)
    def bundle(self):
        return make_briefs(self.corpus,100,True)
    def approved(self):
        b=self.bundle();r=b["briefs"][0]
        r.update(question="Hva kan forsøket fortelle om årsaken?",answer="Forsøket viser en forskjell, men gir ikke grunnlag for å isolere årsaken.",
                 explanation="Det fremgår uttrykkelig at årsaken ikke ble isolert.",
                 evidence_quotes=["Årsaken ble ikke isolert i forsøket."],author="Forfatter",reviewer="Kontrollør",
                 training_approved=True,redistribution_approved=True,public_content=True)
        r["checks"]={k:True for k in r["checks"]}
        return b
    def test_only_train_and_no_default_approval(self):
        # Evaluation file deliberately absent: the authoring tool must not read it.
        (self.corpus/"evaluation/test.jsonl").unlink()
        b=self.bundle()
        self.assertEqual(len(b["briefs"]),len(TASKS))
        self.assertEqual({r["source_id"] for r in b["briefs"]},{"train"})
        self.assertFalse(any(r["training_approved"] for r in b["briefs"]))
        with self.assertRaisesRegex(ValueError,"No explicitly reviewed"):approved_rows(self.corpus,b,True)
    def test_explicit_demo_optin(self):
        with self.assertRaisesRegex(ValueError,"explicit synthetic"):make_briefs(self.corpus)
    def test_approved_derivative_keeps_source_group_and_fact_ids(self):
        b=self.approved();rows=approved_rows(self.corpus,b,True)
        self.assertEqual(len(rows),1)
        self.assertEqual(split_for(rows[0]["group_id"]),"train")
        self.assertEqual(rows[0]["canonical_fact_ids"],["synthetic:train"])
        self.assertIn("Kildebelegg",rows[0]["content"]["explanation"])
        normalize(rows[0])
        result=export(self.corpus,b,self.root/"derived.jsonl",True)
        self.assertEqual(result["exported"],1)
        self.assertFalse(result["training_started"])
    def test_reject_tampering_partial_review_and_fake_quote(self):
        for key,val in [("source_text","changed"),("training_approved",False),
                        ("reviewer","Forfatter"),("evidence_quotes",["Dette finnes ikke i kilden."])]:
            b=self.approved();b["briefs"][0][key]=val
            with self.assertRaises(ValueError):approved_rows(self.corpus,b,True)
    def test_reject_duplicate_and_wrong_group(self):
        b=self.approved();b["briefs"].append(dict(b["briefs"][0]))
        with self.assertRaises(ValueError):approved_rows(self.corpus,b,True)
        b=self.approved();b["briefs"][0]["group_id"]="another"
        with self.assertRaises(ValueError):approved_rows(self.corpus,b,True)
    def test_private_destination_and_overwrite(self):
        b=self.approved();p=self.root/"repo";p.mkdir();(p/".git").mkdir()
        with self.assertRaises(ValueError):export(self.corpus,b,p/"out.jsonl",True)
        out=self.root/"out.jsonl";export(self.corpus,b,out,True)
        with self.assertRaises(FileExistsError):export(self.corpus,b,out,True)
if __name__=="__main__":unittest.main()
