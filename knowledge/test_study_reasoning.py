import unittest
import json
import tempfile
from pathlib import Path
from knowledge_graph import sha
from semantic_links import validate_links
from study_reasoning import study_path, prerequisites, run
from freeze_corpus import freeze

CID="a"*64


def fixture(pairs):
    records={key:{"id":key,"title":key,"kind":"subject","text":"Testkilde "+key,
                  "source":{"url":"https://example.invalid/"+key,"revision":"demo"}}
             for key in "abcde"}
    def ref(key):
        text=records[key]["text"]
        return {"record_id":key,"start":0,"end":len(text),"quote":text,
                "text_sha256":sha(text.encode())}
    bundle={"format":"aha-semantic-links-v1","corpus_id":CID,"links":[
        {"id":str(i),"from":a,"to":b,"relation":rel,"approved":True,
         "reviewer":"Synthetic fixture","rationale":"Test relationship",
         "evidence":[ref(a),ref(b)]} for i,(a,b,rel) in enumerate(pairs)]}
    return validate_links(bundle,CID,records),records


P="prerequisite_for"


class ReasoningTests(unittest.TestCase):
    def test_two_step_path_preserves_sources(self):
        links,records=fixture([("a","b",P),("b","c",P)])
        result=study_path(links,records,"a","c")
        self.assertEqual(result["status"],"documented_path")
        self.assertEqual(result["steps"],2)
        self.assertIsNone(result["inferred_relation"])
        self.assertEqual([step["link"]["id"] for step in result["path"]],["0","1"])
        self.assertTrue(all(len(step["link"]["evidence"])==2 for step in result["path"]))

    def test_not_reverse_or_mixed_types(self):
        links,records=fixture([("a","b",P),("b","c","related_to")])
        self.assertEqual(study_path(links,records,"b","a")["status"],"no_documented_path")
        self.assertEqual(study_path(links,records,"a","c")["status"],"no_documented_path")

    def test_depth_limit_and_unknown(self):
        links,records=fixture([("a","b",P),("b","c",P)])
        self.assertEqual(study_path(links,records,"a","c",1)["status"],"search_limit")
        self.assertEqual(prerequisites(links,records,"c",1)["status"],"search_limit")
        self.assertEqual(study_path(links,records,"a","missing")["status"],"not_in_retrieval")

    def test_shortest_deterministic_path(self):
        links,records=fixture([("a","b",P),("b","c",P),("a","d",P),("d","c",P),("a","c",P)])
        result=study_path(list(reversed(links)),records,"a","c")
        self.assertEqual(result["steps"],1)
        self.assertEqual(result["path"][0]["link"]["id"],"4")

    def test_topological_plan(self):
        links,records=fixture([("a","b",P),("a","c",P),("b","d",P),("c","d",P)])
        result=prerequisites(links,records,"d")
        self.assertEqual(result["status"],"documented_plan")
        self.assertEqual([r["record_id"] for r in result["sequence"]],["a","b","c","d"])
        self.assertEqual(len(result["evidence"]),4)

    def test_cycle_abstains(self):
        links,records=fixture([("a","b",P),("b","a",P)])
        result=prerequisites(links,records,"a")
        self.assertEqual(result["status"],"cyclic_prerequisites")
        self.assertEqual(result["sequence"],[])
        self.assertEqual(study_path(links,records,"a","c")["status"],"no_documented_path")

    def test_empty_no_prerequisites(self):
        links,records=fixture([])
        self.assertEqual(prerequisites(links,records,"a")["status"],"no_documented_prerequisites")
        self.assertEqual(study_path(links,records,"a","a")["status"],"same_record")

    def test_pinned_corpus_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"corpus"
            report=freeze([Path(__file__).parent/"examples/demo.jsonl"],root,demo=True)
            cid=report["corpus_id"]
            rows=[json.loads(s) for s in (root/"retrieval/search.jsonl").read_text().splitlines()]
            a,b=rows[:2]
            refs=[{"record_id":r["id"],"start":0,"end":len(r["text"]),
                   "quote":r["text"],"text_sha256":sha(r["text"].encode())} for r in (a,b)]
            bundle={"format":"aha-semantic-links-v1","corpus_id":cid,"links":[{
                "id":"demo-link","from":a["id"],"to":b["id"],"relation":P,
                "approved":True,"reviewer":"Synthetic fixture","rationale":"Test only","evidence":refs}]}
            result=run(root,cid,bundle,b["id"],a["id"],allow_demo=True)
            self.assertEqual(result["status"],"documented_path")
            self.assertEqual(result["mode"],"demo")
            with self.assertRaises(ValueError):
                run(root,cid,bundle,b["id"],a["id"])
