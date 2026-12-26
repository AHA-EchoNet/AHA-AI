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
    def test_pending_pair_resolves_only_unambiguous_title_fragments(self):
        from semantic_links import resolve_pending_pair
        records = {k: {"id": k, "title": title, "kind": kind} for k,title,kind in [
            ("a","Fiktiv Oakland-studie","subject"),
            ("b","Fiktiv Sandvik-studie","subject"),
            ("c","Fiktiv Sandvik-dagbok","writing"),
            ("d","Fiktiv lesesal","subject")]}
        links = [{"id":"link-test","from":"a","to":"b"}]
        result = resolve_pending_pair(records,links,"Oakland","Sandvik")
        self.assertEqual(result["record_ids"],["a","b"])
        self.assertEqual(result["exact_question"],"Sammenlign «Fiktiv Oakland-studie» og «Fiktiv Sandvik-studie»")
        self.assertEqual(resolve_pending_pair(records,links,None,"Sandvik",anchor_id="a"),result)
        for a,b in [("Fiktiv","Sandvik"),("Oakland","studie"),("Oakland","lesesal"),
                    ("Oakland i 2026","Sandvik"),("Oakland?","Sandvik"),("Oakland","Oakland")]:
            self.assertIsNone(resolve_pending_pair(records,links,a,b),(a,b))
        self.assertIsNone(resolve_pending_pair(records,links,"Oakland","Sandvik",anchor_id="a"))
        self.assertIsNone(resolve_pending_pair(records,links,None,"Sandvik",anchor_id="unknown"))
        self.assertIsNone(resolve_pending_pair(records,links+[{**links[0],"id":"duplicate"}],"Oakland","Sandvik"))
        records["e"]={"id":"e","title":"Fiktiv Sandvik-kartlegging","kind":"subject"}
        self.assertIsNone(resolve_pending_pair(records,links,"Oakland","Sandvik"))
        self.assertIsNotNone(resolve_pending_pair(records,links,"Oakland","Fiktiv Sandvik-studie"))
        records["e"]["title"]="Fiktiv Sandvik-studie"
        self.assertIsNone(resolve_pending_pair(records,links,"Oakland","Fiktiv Sandvik-studie"))

    def test_evidence_assessment_binds_exact_full_sentences_and_revisions(self):
        from semantic_links import pending_evidence_assessment
        records={k:{"id":k,"title":k,"kind":"subject","text":text,
                    "source":{"url":"https://example.invalid/"+k,"revision":rev},
                    "evidence":[{"source":{"url":"https://example.invalid/"+k,"revision":rev},
                                  "origin":{"local_editorial_summary":{"reviewed_paragraph":True}}}]}
                 for k,text,rev in [("a","Den første fiktive tabellen viser 12. Den gjelder én måling.","v1"),
                                    ("b","Den andre fiktive tabellen viser 14. Den gjelder en ny måling.","v2")]}
        valid={"classification":"revision","observations":[
               {"record_id":"a","statement":"Den første fiktive tabellen viser 12.","source_revision":"v1"},
               {"record_id":"b","statement":"Den andre fiktive tabellen viser 14.","source_revision":"v2"}],
               "comparison":"De to fiktive målingene er ikke identiske.",
               "revision":"Vis begge tabeller med hver sin dato.",
               "limit":"Dette fastslår ingen årsak til forskjellen.",
               "next_check":"Sammenlign måleforhold og referanseperioder."}
        self.assertEqual(pending_evidence_assessment(valid,{"a","b"},records),valid)
        for field,value in [("statement","Den første fiktive tabellen"),("statement","Den første fiktive tabellen viser 99."),
                            ("source_revision","v3"),("record_id","b"),("record_id","other")]:
            bad=copy.deepcopy(valid);bad["observations"][0][field]=value
            with self.assertRaises(ValueError):pending_evidence_assessment(bad,{"a","b"},records)
        for field,value in [("classification","confirmed_cause"),("limit","<markup>"),("comparison","for kort")]:
            bad=copy.deepcopy(valid);bad[field]=value
            with self.assertRaises(ValueError):pending_evidence_assessment(bad,{"a","b"},records)
        bad=copy.deepcopy(valid);bad["approved"]=True
        with self.assertRaises(ValueError):pending_evidence_assessment(bad,{"a","b"},records)
        other=copy.deepcopy(records);other["a"]["evidence"][0]["origin"]["local_editorial_summary"]["reviewed_paragraph"]=False
        with self.assertRaises(ValueError):pending_evidence_assessment(valid,{"a","b"},other)

    def test_third_evidence_binds_local_authority_and_exact_text(self):
        from semantic_links import pending_evidence_update
        from knowledge import LOCAL_RETRIEVAL_SCOPE,LOCAL_RETRIEVAL_AUTH
        records={}
        for rid,rev,text in (("a","v1","Første fiktive tabell viser 12. Den er eldre."),
                             ("b","v2","Andre fiktive tabell viser 14. Den er nyere."),
                             ("c","v3","Tredje fiktive tabell viser 13. Den har en annen metode.")):
            r=record(rid,text,"subject")
            r["source"]["revision"]=rev
            r.update(use_scope=LOCAL_RETRIEVAL_SCOPE,split=LOCAL_RETRIEVAL_SCOPE,authorization=dict(LOCAL_RETRIEVAL_AUTH))
            r["evidence"]=[{"source":r["source"],"origin":{"local_editorial_summary":{"reviewed_paragraph":True}}}]
            records[rid]=r
        valid={"record_id":"c","statement":"Tredje fiktive tabell viser 13.","source_revision":"v3",
               "text_sha256":sha(records["c"]["text"].encode()),"source_urls":["https://example.invalid/c"],
               "comparison":"Den tredje fiktive verdien er en separat måling.",
               "what_changes":"Vurder den tredje verdien som et eget belegg.",
               "what_remains":"De to opprinnelige målingene er uendret.",
               "next_check":"Kontroller at enhetene er sammenlignbare."}
        prior={"classification":"revision"}
        self.assertEqual(pending_evidence_update(valid,{"a","b"},records,prior),valid)
        for k,v in [("record_id","a"),("record_id","missing"),("source_revision","v2"),("statement","Tredje fiktive tabell viser 13"),("text_sha256","0"*64),("source_urls",["https://example.invalid/a"]),("what_changes","<markup>")]:
            with self.assertRaises(ValueError):pending_evidence_update(dict(valid,**{k:v}),{"a","b"},records,prior)
        with self.assertRaises(ValueError):pending_evidence_update(dict(valid,approved=True),{"a","b"},records,prior)
        with self.assertRaises(ValueError):pending_evidence_update(valid,{"a","b"},records,None)
        other=copy.deepcopy(records);other["c"]["authorization"]["training_approved"]=True
        with self.assertRaises(ValueError):pending_evidence_update(valid,{"a","b"},other,prior)
        other=copy.deepcopy(records);other["c"]["source"]["url"]=other["a"]["source"]["url"]
        with self.assertRaises(ValueError):pending_evidence_update(valid,{"a","b"},other,prior)
        other=copy.deepcopy(records);other["c"]["evidence"][0]["origin"]["local_editorial_summary"]["reviewed_paragraph"]=False
        with self.assertRaises(ValueError):pending_evidence_update(valid,{"a","b"},other,prior)

    def test_numeric_observations_exact_spans_decimal_and_scope(self):
        from semantic_links import pending_numeric_observations, numeric_comparison
        records={k:record(k,text,"subject") for k,text in (
            ("a","Fiktiv rapport angir 12,20 prosent ved målingen."),
            ("b","Fiktiv rapport angir 15,75 prosent ved målingen."),
            ("c","Fiktiv rapport angir 13,50 prosent ved målingen."))}
        obs=[];annotations=[]
        for rid,span in (("a","12,20 prosent"),("b","15,75 prosent"),("c","13,50 prosent")):
            text=records[rid]["text"];start=text.index(span)
            obs.append(dict(record_id=rid,statement=text,source_revision="demo"))
            annotations.append(dict(record_id=rid,span=span,start=start,end=start+len(span),
                 unit="percent",quantity="andel",target="prøve, 2020",reference="samme utvalg",
                 kind="measurement",method="metode "+rid,version="2020",precision="rounded"))
        assessed={"observations":obs[:2]}
        bound=pending_numeric_observations(annotations,{"a","b"},records,assessed,obs[2])
        result=numeric_comparison(bound)
        self.assertEqual([p["absolute_difference"] for p in result["pairs"]],["3.55","1.30","2.25"])
        self.assertTrue(all(p["approximate"] and p["different_methods"] for p in result["pairs"]))
        self.assertEqual(result["pairs"][0]["unit_label"],"prosentpoeng")
        self.assertFalse(result["approved"])
        for key,value in (("target","annet år"),("reference","annet utvalg"),("quantity","annet mål"),("unit","percentage_points"),("kind","projection")):
            changed=copy.deepcopy(bound);changed[0][key]=value
            r=numeric_comparison(changed)
            self.assertTrue(all(not p["comparable"] and "absolute_difference" not in p and key in p["mismatch"] for p in r["pairs"][:2]))
        for field,value in (("start",annotations[0]["start"]+1),("end",annotations[0]["end"]-1),
                            ("span","2,20 prosent"),("record_id","b"),("unit","people"),("version",""),("precision","certain")):
            bad=copy.deepcopy(annotations);bad[0][field]=value
            with self.assertRaises(ValueError):pending_numeric_observations(bad,{"a","b"},records,assessed,obs[2])
        bad=copy.deepcopy(annotations);bad[0]["span"]="2,20 prosent";bad[0]["start"]+=1
        with self.assertRaises(ValueError):pending_numeric_observations(bad,{"a","b"},records,assessed,obs[2])
        with self.assertRaises(ValueError):pending_numeric_observations(annotations,{"a","b"},records,assessed,None)
        with self.assertRaises(ValueError):pending_numeric_observations(annotations[:1],{"a","b"},records,assessed,None)

    def test_space_grouped_area_requires_complete_number_and_exact_unit(self):
        from semantic_links import pending_numeric_observations, numeric_comparison
        records={"a":record("a","Fiktiv tabell: 12 345 kvadratkilometer i område A.","subject"),
                 "b":record("b","Fiktiv tabell: 12 000 km² i område A.","subject")}
        observations=[dict(record_id=rid,statement=records[rid]["text"],source_revision="demo") for rid in records]
        annotations=[]
        for rid,span in (("a","12 345 kvadratkilometer"),("b","12 000 km²")):
            start=records[rid]["text"].index(span)
            annotations.append(dict(record_id=rid,span=span,start=start,end=start+len(span),
                unit="square_kilometer",quantity="areal",target="område A",reference="tørrflate",
                kind="measurement",method="rapport "+rid,version="v1",precision="rounded"))
        assessed={"observations":observations}
        bound=pending_numeric_observations(annotations,set(records),records,assessed,None)
        self.assertEqual([x["value"] for x in bound],["12345","12000"])
        self.assertEqual(numeric_comparison(bound)["pairs"][0]["absolute_difference"],"345")
        for substring in ("345 kvadratkilometer","2 345 kvadratkilometer","12 345 kvadrat"):
            bad=copy.deepcopy(annotations);bad[0]["span"]=substring
            bad[0]["start"]=records["a"]["text"].index(substring);bad[0]["end"]=bad[0]["start"]+len(substring)
            with self.assertRaises(ValueError):pending_numeric_observations(bad,set(records),records,assessed,None)
        for malformed in ("12 34","1 23 45","012 345","12  345"):
            changed=copy.deepcopy(annotations);text="Fiktiv tabell: "+malformed+" kvadratkilometer."
            obs=copy.deepcopy(observations);obs[0]["statement"]=text
            rr=copy.deepcopy(records);rr["a"]["text"]=text
            span=malformed+" kvadratkilometer";changed[0].update(span=span,start=text.index(span),end=text.index(span)+len(span))
            with self.assertRaises(ValueError):pending_numeric_observations(changed,set(rr),rr,{"observations":obs},None)

    def test_pending_investigation_is_bounded_and_not_approval(self):
        from semantic_links import pending_investigation
        from copy import deepcopy
        valid={"scenario":"Et hypotetisk forsøk gir ulike resultater.",
               "alternatives":[{"hypothesis":"Forskjellen kan skyldes tidspunktet.","observation":"Sammenlign samme metode på ulike tidspunkt."},
                               {"hypothesis":"Forskjellen kan skyldes arbeidsmåten.","observation":"Sammenlign ulike metoder samtidig."}],
               "discriminator":"Varier de to faktorene uavhengig av hverandre.",
               "limit":"Dette er mulige forklaringer, ingen er bekreftet."}
        self.assertEqual(pending_investigation(valid),valid)
        for field in ("scenario","alternatives","discriminator","limit"):
            bad=deepcopy(valid);bad.pop(field)
            with self.assertRaises(ValueError):pending_investigation(bad)
        for value in ("for kort", "<script>Fiktiv skadelig tekst</script>", "A"*701):
            bad=deepcopy(valid);bad["limit"]=value
            with self.assertRaises(ValueError):pending_investigation(bad)
        bad=deepcopy(valid);bad["alternatives"][1]=deepcopy(bad["alternatives"][0])
        with self.assertRaises(ValueError):pending_investigation(bad)
        bad=deepcopy(valid);bad["approved"]=True
        with self.assertRaises(ValueError):pending_investigation(bad)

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

    def test_optional_rationale_sources_preserved_and_validated(self):
        records,bundle=fixture()
        bundle["links"][0]["rationale_source_urls"]=["https://example.invalid/b","https://example.invalid/a"]
        self.assertEqual(validate_links(bundle,CID,records)[0]["rationale_source_urls"],
                         ["https://example.invalid/a","https://example.invalid/b"])
        for bad in ([],["https://example.invalid/a"]*2,["javascript:alert(1)"],
                    ["https://someone:secret@example.invalid/"], "https://example.invalid/a"):
            bundle["links"][0]["rationale_source_urls"]=bad
            with self.assertRaises(ValueError):
                validate_links(bundle,CID,records)

    def test_order_is_stable(self):
        records,bundle=fixture()
        expected=validate_links(bundle,CID,records)
        bundle["links"].reverse()
        for link in bundle["links"]:
            link["evidence"].reverse()
        self.assertEqual(validate_links(bundle,CID,records),expected)


class FagverkProposalTests(unittest.TestCase):
    def setUp(self):
        from hashlib import sha256
        self.rev = "b"*40
        self.records = {}
        self.endpoints = []
        for rid,title,text in [("r1","A","Den første fiktive definisjonen."),
                               ("r2","B","Den andre fiktive definisjonen.")]:
            path="data/fagverk/test/"+rid+".json"
            key="concept:"+rid
            source={"url":"https://github.com/Paradispartiet/History-Go/blob/"+self.rev+"/"+path,
                    "revision":self.rev,"rights":"synthetic test only","reviewer":"Test reviewer"}
            self.records[rid]={"id":rid,"kind":"subject","split":"train","title":title,
                               "text":text,"source":source,"group_id":"test",
                               "canonical_fact_ids":["synthetic-"+rid],
                               "evidence":[{"source":source,"origin":{"record_key":key,
                                "trace_type":"concept_definition","claim_ids":[]}}]}
            self.endpoints.append({"path":path,"record_key":key,
                                   "sha256":sha256(text.encode()).hexdigest(),
                                   "source_revision":self.rev})
        self.packet={"status":"review_proposals_only","approved":False,
                     "source_revision":self.rev,"pairs":[{"titles":["A","B"],
                       "endpoints":self.endpoints,"classification":"contrast_candidate",
                       "rationale_proposal":"Fiktiv forskjell.","review_note":"Test only.",
                       "source_urls":["https://example.invalid/test"],"approved":False}]}

    def prepare(self):
        from semantic_links import fagverk_contrast_proposals
        return fagverk_contrast_proposals(self.packet,CID,self.records)

    def test_exact_origin_pending_not_runtime(self):
        report=self.prepare()
        self.assertEqual(report["approved"],0)
        self.assertFalse(report["canonical_write"])
        self.assertEqual(report["outcomes"][0]["status"],"bound_pending_semantic_review")
        bundle=report["pending_bundle"]
        self.assertEqual(len(bundle["links"]),1)
        with self.assertRaisesRegex(ValueError,"Explicit semantic review"):
            validate_links(bundle,CID,self.records)
        # Explicit human decision is separate, and the original validator
        # still checks both exact spans. Test authorization is fictional.
        bundle["links"][0].update(approved=True,reviewer="Synthetic reviewer")
        validated=validate_links(bundle,CID,self.records)
        self.assertEqual(len(validated),1)
        self.assertEqual(validated[0]["rationale_source_urls"],["https://example.invalid/test"])

    def test_absent_heldout_and_changed_text(self):
        for change in ("absent","holdout","text","title","revision","key","trace","url"):
            with self.subTest(change=change):
                self.setUp()
                row=self.records["r2"]
                if change=="absent": del self.records["r2"]
                if change=="holdout": row["split"]="test"
                if change=="text": row["text"]+=" Endret."
                if change=="title": row["title"]="C"
                if change=="revision": row["evidence"][0]["source"]["revision"]="c"*40
                if change=="key": row["evidence"][0]["origin"]["record_key"]="concept:wrong"
                if change=="trace": row["evidence"][0]["origin"]["trace_type"]="claim_supported"
                if change=="url": row["evidence"][0]["source"]["url"]="https://example.invalid"
                report=self.prepare()
                self.assertEqual(report["outcomes"][0]["status"],"unresolved")
                self.assertEqual(report["pending_bundle"]["links"],[])

    def test_related_and_holds_do_not_become_contrast(self):
        for label in ("hold_definition_revision","related_to_candidate","related_to_hold"):
            self.packet["pairs"][0]["classification"]=label
            report=self.prepare()
            self.assertEqual(report["outcomes"][0]["status"],"held_not_contrast")
            self.assertEqual(report["pending_bundle"]["links"],[])

    def test_deduplicated_record_by_exact_citation(self):
        row=self.records.pop("r2")
        row["id"]="canonical-id"
        row["source"]={"url":"https://example.invalid/other","revision":"other"}
        self.records[row["id"]]=row
        # Exact source was preserved as an additional citation.
        report=self.prepare()
        self.assertEqual(report["outcomes"][0]["status"],"bound_pending_semantic_review")
        self.assertEqual(report["pending_bundle"]["links"][0]["from"],"canonical-id")

    def test_ambiguous_and_duplicate_are_not_admitted(self):
        duplicate=copy.deepcopy(self.records["r2"])
        duplicate["id"]="duplicate"
        self.records["duplicate"]=duplicate
        self.assertEqual(self.prepare()["outcomes"][0]["reasons"][0]["status"],"ambiguous")
        proposal=copy.deepcopy(self.packet["pairs"][0])
        proposal["titles"].reverse()
        proposal["endpoints"].reverse()
        self.packet["pairs"].append(proposal)
        with self.assertRaisesRegex(ValueError,"Repeated"):
            self.prepare()

    def test_no_forged_approval_or_unpinned_origin(self):
        for change in ("approved","revision","sha","path","http"):
            with self.subTest(change=change):
                self.setUp()
                if change=="approved": self.packet["pairs"][0]["approved"]=True
                if change=="revision": self.endpoints[0]["source_revision"]="c"*40
                if change=="sha": self.endpoints[0]["sha256"]="bad"
                if change=="path": self.endpoints[0]["path"]="data/fagverk/../other.json"
                if change=="http": self.packet["pairs"][0]["source_urls"]=["http://example.invalid"]
                with self.assertRaises(ValueError):
                    self.prepare()

    def test_cli_reads_frozen_retrieval_only_and_keeps_private(self):
        import json, os, subprocess, sys, tempfile
        from pathlib import Path
        from semantic_links import prepare_fagverk
        from knowledge_graph import sha
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            (root/"retrieval").mkdir()
            raw=("".join(json.dumps(row,ensure_ascii=False)+"\n"
                         for row in self.records.values())).encode()
            (root/"retrieval/search.jsonl").write_bytes(raw)
            manifest={"format":"aha-corpus-v1","mode":"reviewed","files":{
                "retrieval/search.jsonl":{"sha256":sha(raw),"bytes":len(raw)}}}
            def pin():
                data=json.dumps(manifest).encode()
                (root/"manifest.json").write_bytes(data)
                cid=sha(data)
                (root/"manifest.sha256").write_text(cid+"\n")
                return cid
            cid=pin()
            packet=root/"proposals.json"
            packet.write_text(json.dumps(self.packet))
            out=root/"pending.json"
            cmd=[sys.executable,str(Path(__file__).with_name("semantic_links.py")),
                 str(root),cid,str(packet),"--prepare-fagverk","--out",str(out)]
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(r.stdout,"")
            self.assertEqual(out.stat().st_mode & 0o777,0o600)
            self.assertEqual(json.loads(out.read_text())["approved"],0)
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertFalse((root/"evaluation").exists())
            with self.assertRaises(ValueError):
                prepare_fagverk(root,"d"*64,self.packet)
            manifest["mode"]="demo"
            demo=pin()
            with self.assertRaises(ValueError):
                prepare_fagverk(root,demo,self.packet)
