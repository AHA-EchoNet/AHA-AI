"""Synthetic strict Biology inventory: no factual or training approval."""
import copy,json,tempfile,unittest
from pathlib import Path
from historygo_text import export
from source_review import prepare,approved_export,batch_local_retrieval
REPO="Paradispartiet/History-Go";REV="a"*40;PATH="data/fagverk/natur/biologi/fiktiv-biologi.json"
def fixture():
 claim={"id":"bio01-01-1","topic_id":"bio01-t01","claim":"En oppdiktet påstand for en teknisk kontroll.","status":"verified","source_ids":["src-test"]}
 chapter={"schema":"history_go_fagverk_biologi_strict_domain_v1","subject_id":"natur","canonical_subcategory_id":"biologi",
          "id":"fiktiv-biologi","chapter_id":"fiktiv-biologi","source_registry":"data/fag/natur/biologi/source_registry_v1.json",
          "source_first":{"source_ids":["src-test"],"topic_briefs":[{"id":"bio01-t01","title":"Fiktivt tema","planned_claim_ids":[claim["id"]]}]},
          "verifiedClaims":[claim],"modules":[{"id":"bio01-m01","sections":[{"id":"bio01-t01","title":"Fiktivt tema",
             "paragraphs":[{"claim_id":claim["id"],"source_ids":["src-test"],"text":"En fiktiv fagtekst for teknisk testing."}]}]}],
          "assessment":{"questions":[{"id":"bio01-q01","topic_id":"bio01-t01","choices":["A","B","C","D"],"correctIndex":0}],
                        "caseTasks":[{"id":"bio01-case01","source_ids":["src-test"]}]}}
 registry={"schema":"history_go_biologi_source_registry_v1","owner_subject_id":"natur","canonical_subcategory_id":"biologi",
           "sources":[{"id":"src-test","url":"https://example.invalid/test","label":"Syntetisk kilde","publisher":"Fiktiv test","type":"synthetic","source_location":"Testpassasje"}]}
 return chapter,registry
def raw(x):return json.dumps(x,ensure_ascii=False).encode()
class StrictBiologyTests(unittest.TestCase):
 def test_pending_lane_exact_existing_identity_only(self):
  a,b=fixture();snapshot={"revision":REV,"lock_sha256":"b"*64,"unit_count":2,"registry_count":2,
       "index":{"ku_natur_existing_test":({"canonical_claim":a["verifiedClaims"][0]["claim"],"subject_id":"natur","status":"draft"},"knowledge_units.generated.json"),
                "ku_natur_other_test":({"canonical_claim":"En annen fiktiv påstand.","subject_id":"natur","status":"reviewed"},"subjects/natur/knowledge_units.generated.json")}}
  r=prepare(raw(a),"fagverk",REPO,REV,PATH,raw(b),canonical_snapshot=snapshot)
  d=r["strict_biology_review"];self.assertEqual(d["claim_count"],1);self.assertEqual(d["questions_held"],1);self.assertEqual(d["cases_held"],1)
  self.assertEqual(d["canonical_snapshot"]["unit_count"],2)
  x=r["records"]["bio01-01-1"];self.assertFalse(x["training_approved"]);self.assertFalse(x["redistribution_approved"])
  self.assertEqual(x["canonical_fact_ids"],[])
  self.assertEqual(x["canonical_identity_preflight"]["existing_matches"][0]["knowledge_unit_id"],"ku_natur_existing_test")
  self.assertFalse(x["canonical_identity_preflight"]["canonical_id_allocated"])
  self.assertTrue(x["pending_claim_sources"][0]["issues"])
  bad=copy.deepcopy(snapshot);bad["revision"]="c"*40
  with self.assertRaises(ValueError):prepare(raw(a),"fagverk",REPO,REV,PATH,raw(b),canonical_snapshot=bad)
 def test_malformed_bindings_rejected(self):
  a,b=fixture()
  variants=[
   lambda c,r:c.update(subject_id="vitenskap"),
   lambda c,r:c.update(id="andre"),
   lambda c,r:c.update(source_registry="data/fake.json"),
   lambda c,r:r.update(owner_subject_id="vitenskap"),
   lambda c,r:r["sources"][0].update(url="http://example.invalid/test"),
   lambda c,r:r["sources"][0].update(url="https://user:secret@example.invalid/test"),
   lambda c,r:r["sources"].append(copy.deepcopy(r["sources"][0])),
   lambda c,r:c["verifiedClaims"].append(copy.deepcopy(c["verifiedClaims"][0])),
   lambda c,r:c["verifiedClaims"][0].update(status="reviewed"),
   lambda c,r:c["verifiedClaims"][0].update(topic_id="unknown"),
   lambda c,r:c["verifiedClaims"][0].update(source_ids=["other"]),
   lambda c,r:c["modules"][0]["sections"][0]["paragraphs"][0].update(source_ids=["other"]),
   lambda c,r:c["modules"][0]["sections"][0]["paragraphs"][0].update(claim_id="unknown"),
   lambda c,r:c["modules"][0]["sections"][0]["paragraphs"].append(copy.deepcopy(c["modules"][0]["sections"][0]["paragraphs"][0])),
   lambda c,r:c["source_first"]["topic_briefs"][0].update(planned_claim_ids=["other"]),
   lambda c,r:c["assessment"]["questions"][0].update(correctIndex=4),
   lambda c,r:c["assessment"]["caseTasks"][0].update(source_ids=["other"])]
  for mut in variants:
   with self.subTest(mut=mut):
    cc,rr=copy.deepcopy(a),copy.deepcopy(b);mut(cc,rr)
    with self.assertRaises(ValueError):prepare(raw(cc),"fagverk",REPO,REV,PATH,raw(rr))
  with self.assertRaises(ValueError):prepare(raw(a),"fagverk",REPO,REV,PATH)
  with self.assertRaises(ValueError):prepare(raw(a),"fagverk",REPO,REV,PATH,raw(b),raw(b))
 def test_no_export_even_with_forged_old_flags(self):
  a,b=fixture();r=prepare(raw(a),"fagverk",REPO,REV,PATH,raw(b))
  for x in r["records"].values():x.update(training_approved=True,redistribution_approved=True,public_content=True,rights="test",reviewer="test",group_id="test",canonical_fact_ids=["ku_natur_fake"],local_retrieval_approved=True)
  for fake in (r,{k:v for k,v in r.items() if k!="strict_biology_review"}):
   with self.assertRaises(ValueError):approved_export(raw(a),fake,raw(b))
   with self.assertRaises(ValueError):export(raw(a),fake,raw(b),local_retrieval=True)
   with self.assertRaises(ValueError):export(raw(a),fake,raw(b),local_retrieval=False)
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)
   for name,value in [("a",a),("b",b),("r",r)]: (p/(name+".json")).write_bytes(raw(value))
   with self.assertRaises(ValueError):batch_local_retrieval([(p/"a.json",p/"r.json",p/"b.json")],p/"out")
   self.assertFalse((p/"out").exists())
if __name__=="__main__":unittest.main()
