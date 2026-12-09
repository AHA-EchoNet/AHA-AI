import copy
import tempfile
import unittest
import shutil
from pathlib import Path

from knowledge_graph import build_graph, related, load_rows
from freeze_corpus import freeze

DEMO=Path(__file__).parent/"examples"/"demo.jsonl"


def row(key,group,facts=(),kind="subject"):
    return {"id":key,"split":"train","kind":kind,"title":key,"group_id":group,
            "canonical_fact_ids":list(facts),"text":"Test: "+key,
            "source":{"url":"https://example.invalid/source","revision":"demo"}}


class GraphTests(unittest.TestCase):
    def test_related_and_provenance(self):
        rows=[row("a","g",["f"]),row("b","g",["f"],"place"),
              row("c","g"),row("d","other")]
        graph,records=build_graph(rows)
        self.assertEqual(len(graph["nodes"]),8)
        hits=related(graph,records,"a")["related"]
        self.assertEqual([r["record_id"] for r in hits],["b","c"])
        self.assertEqual(len(hits[0]["connections"]),2)
        self.assertEqual(hits[0]["quote"],"Test: b")
        self.assertEqual(hits[0]["evidence"][0]["source"]["revision"],"demo")
        self.assertEqual(related(graph,records,"d")["status"],"no_related_records")

    def test_determinism(self):
        rows=[row("a","g"),row("b","g")]
        self.assertEqual(build_graph(rows)[0],build_graph(list(reversed(rows)))[0])

    def test_fact_group_conflict(self):
        with self.assertRaises(ValueError):
            build_graph([row("a","g",["f"]),row("b","h",["f"])])

    def test_forbidden_records(self):
        for bad in ({**row("a","g"),"split":"test"},row("a","g",kind="quiz")):
            with self.assertRaises(ValueError):
                build_graph([bad])
        with self.assertRaises(ValueError):
            build_graph([row("a","g"),row("a","g")])

    def test_verified_index_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"corpus"
            report=freeze([DEMO],root,demo=True)
            shutil.rmtree(root/"trainer")
            shutil.rmtree(root/"evaluation")
            cid=report["corpus_id"]
            with self.assertRaises(ValueError):
                load_rows(root,cid)
            rows,mode=load_rows(root,cid,True)
            self.assertEqual(mode,"demo")
            self.assertTrue(rows)
            graph,records=build_graph(rows)
            self.assertEqual(len(records),len(rows))
            self.assertEqual(related(graph,records,"absent")["status"],"not_in_retrieval")
            with (root/"retrieval/search.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError,"checksum"):
                load_rows(root,cid,True)


if __name__=="__main__":
    unittest.main()
