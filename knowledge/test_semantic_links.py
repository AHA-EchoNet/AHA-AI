import copy
import unittest
from semantic_links import validate_links, neighbors
from knowledge_graph import sha

CID="a"*64


def record(ident,text,kind):
    return {"id":ident,"title":ident,"kind":kind,"text":text,
            "source":{"url":"https://example.invalid/"+ident,"revision":"demo"}}


def fixture():
    records={"a":record("a","Et syntetisk fagbegrep.","subject"),
             "b":record("b","Et syntetisk eksempel.","writing"),
             "c":record("c","Et annet testutdrag.","language")}
    def evidence(rid):
        text=records[rid]["text"]
        return {"record_id":rid,"start":0,"end":len(text),"quote":text,
                "text_sha256":sha(text.encode())}
    def link(ident,left,right,relation):
        return {"id":ident,"from":left,"to":right,"relation":relation,
                "approved":True,"reviewer":"Synthetic test reviewer","rationale":"Test link only",
                "evidence":[evidence(left),evidence(right)]}
    bundle={"format":"aha-semantic-links-v1","corpus_id":CID,
            "links":[link("l1","b","a","example_of"),link("l2","a","c","related_to")]}
    return records,bundle


class SemanticTests(unittest.TestCase):
    def test_connections_and_evidence(self):
        records,bundle=fixture()
        links=validate_links(bundle,CID,records)
        hits=neighbors(links,records,"a")["connections"]
        self.assertEqual([r["direction"] for r in hits],["incoming","symmetric"])
        self.assertEqual(hits[0]["link"]["evidence"][0]["citations"][0]["source"]["revision"],"demo")

    def test_no_transitive_invention(self):
        records,bundle=fixture()
        links=validate_links(bundle,CID,records)
        self.assertEqual([r["target_id"] for r in neighbors(links,records,"b")["connections"]],["a"])
        self.assertEqual(neighbors(links,records,"absent")["status"],"not_in_retrieval")

    def test_missing_approval_and_endpoints(self):
        for field,value in [("approved",False),("to","held-out"),("relation","causes")]:
            records,bundle=fixture()
            bundle["links"][0][field]=value
            with self.assertRaises(ValueError):
                validate_links(bundle,CID,records)

    def test_quote_and_hash(self):
        for field,value in [("quote","Invented"),("text_sha256","0"*64),("start",True)]:
            records,bundle=fixture()
            bundle["links"][0]["evidence"][0][field]=value
            with self.assertRaises(ValueError):
                validate_links(bundle,CID,records)

    def test_both_sources_required(self):
        records,bundle=fixture()
        bundle["links"][0]["evidence"].pop()
        with self.assertRaises(ValueError):
            validate_links(bundle,CID,records)

    def test_symmetric_duplicate_and_stale_corpus(self):
        records,bundle=fixture()
        with self.assertRaises(ValueError):
            validate_links(bundle,"b"*64,records)
        duplicate=copy.deepcopy(bundle["links"][1])
        duplicate.update(id="l3",**{"from":"c","to":"a"})
        bundle["links"].append(duplicate)
        with self.assertRaises(ValueError):
            validate_links(bundle,CID,records)

    def test_order_is_stable(self):
        records,bundle=fixture()
        expected=validate_links(bundle,CID,records)
        bundle["links"].reverse()
        for link in bundle["links"]:
            link["evidence"].reverse()
        self.assertEqual(validate_links(bundle,CID,records),expected)
