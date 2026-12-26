"""Bounded, reviewed temporal reports; synthetic-only regression fixtures."""
import copy,json,http.client,threading
from unittest import TestCase
from pathlib import Path
from tempfile import TemporaryDirectory
from test_reviewed_year_scopes import year,QUESTION,YEAR_A,YEAR_B
from test_reviewed_source_reports import fixture
from knowledge import normalize, reviewed_calendar_bounds
from freeze_corpus import freeze_local_retrieval,verify
from aha_assistant import ask, load_index
from answer_audit import audit
from aha_web import make_server

def temporal(name,value,kind,scope=YEAR_A,url=None):
    if kind=="calendar_year":
        return year(name,value,scope,url=url)
    r=year(name,"1200",scope,url=url)
    note=r["origin"]["local_editorial_summary"]
    note["reviewed_source_report"]={"scope":scope,"unit":"årstall","value_text":value,"kind":kind}
    r["content"]["text"]=f"Kilde {name} oppgir perioden {value} for den avgrensede hendelsen. "+note["reviewed_limit"]
    return r

class CalendarIntervalTests(TestCase):
    def corpus(self,rows):
        td=TemporaryDirectory();self.addCleanup(td.cleanup);d=Path(td.name)
        p=d/"notes.jsonl";p.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows))
        o=d/"frozen";f=freeze_local_retrieval([p],o)
        return o,f["corpus_id"]

    def query(self,rows):
        out,cid=self.corpus(rows)
        return ask(out,cid,QUESTION,local_retrieval=True)

    def example(self,value="1935",scope=YEAR_A):
        return [temporal("A","1930-årene","calendar_decade"),temporal("B",value,"calendar_year",scope)]

    def check_relation(self,rows,expected):
        r=self.query(rows)
        self.assertEqual(r["status"],"grounded_scoped_reports")
        self.assertIsNone(r["answer"])
        self.assertNotIn("source_report_values",r)
        self.assertNotIn("source_report_difference",r)
        self.assertFalse(r["answer_audit"]["factual_truth_verified"])
        self.assertEqual(r["calendar_relations"][0]["relation"],expected)
        self.assertFalse(r["calendar_relations"][0]["truth_verified"])
        self.assertFalse(r["calendar_relations"][0]["canonical_write"])
        return r

    def test_decade_and_year_overlap_same_scope(self):
        r=self.check_relation(self.example(),"overlap")
        self.assertEqual(r["scoped_source_reports"][0]["value"],{"start_year":1930,"end_year":1939})
        self.assertEqual(r["scoped_source_reports"][0]["value_text"],"1930-årene")
        self.assertEqual(r["scoped_source_reports"][1]["value"],1935)
        self.assertIn("ikke uavhengig bekreftelse",r["message"])

    def test_nonoverlap_same_scope_not_adjudicated(self):
        r=self.check_relation(self.example("1943"),"non_overlap")
        self.assertIn("avvik mellom kildeutsagnene",r["message"])
        self.assertIn("ikke bevis",r["message"])

    def test_different_scope_is_not_comparable(self):
        r=self.check_relation(self.example("1943",YEAR_B),"scope_not_comparable")
        self.assertFalse(r["calendar_relations"][0]["same_registered_scope"])
        self.assertNotIn("avvik mellom kildeutsagnene",r["message"])

    def test_inclusive_endpoints(self):
        for value in ["1930","1939"]:
            self.check_relation(self.example(value),"overlap")
        for value in ["1929","1940"]:
            self.check_relation(self.example(value),"non_overlap")

    def test_range_and_decade_original_text_preserved(self):
        r=self.check_relation([temporal("A","1935–1942","calendar_interval"),temporal("B","1930-årene","calendar_decade")],"overlap")
        self.assertEqual(r["scoped_source_reports"][0]["value_text"],"1935–1942")
        self.assertEqual(r["scoped_source_reports"][0]["value"],{"start_year":1935,"end_year":1942})
        self.check_relation([temporal("A","1935-1942","calendar_interval"),temporal("B","1943-1948","calendar_interval")],"non_overlap")

    def test_three_sources_all_pairs_separately_scoped(self):
        r=self.query([*self.example("1939"),temporal("C","1943–1945","calendar_interval",YEAR_B)])
        self.assertEqual([rel["relation"]for rel in r["calendar_relations"]],["overlap","scope_not_comparable","scope_not_comparable"])
        self.assertEqual(len(r["evidence"]),3)

    def test_same_url_not_distinct_documents(self):
        r=self.query([temporal("A","1930-årene","calendar_decade"),temporal("B","1943","calendar_year",url="https://example.org/doc-A")])
        self.assertEqual(r["status"],"ambiguous")
        self.assertNotIn("calendar_relations",r)

    def test_different_target_not_compared(self):
        a,b=self.example()
        b["canonical_fact_ids"]=["ku_separate_target"];b["group_id"]="ku_separate_target"
        b["origin"]["claim_ids"]=["ku_separate_target"];b["origin"]["local_editorial_summary"]["source_claim_reference"]="ku_separate_target"
        r=self.query([a,b])
        self.assertEqual(r["status"],"ambiguous")
        self.assertNotIn("calendar_relations",r)

    def test_mixed_numeric_competitor_not_compared(self):
        a,b=self.example()
        c=fixture("C","1935");n=c["origin"]["local_editorial_summary"]
        n["reviewed_questions"]=[QUESTION];n["reviewed_direct_questions"]=[QUESTION]
        r=self.query([a,b,c])
        self.assertEqual(r["status"],"ambiguous")
        self.assertNotIn("calendar_relations",r)

    def test_unreviewed_competing_answer_not_silently_omitted(self):
        a,b=self.example()
        c=temporal("C","1943","calendar_year")
        c["origin"]["local_editorial_summary"].pop("reviewed_source_report")
        r=self.query([a,b,c])
        self.assertEqual(r["status"],"ambiguous")
        self.assertNotIn("calendar_relations",r)

    def test_strict_decade_range_values(self):
        for kind,value in [("calendar_decade","1935-årene"),("calendar_decade","1930"),("calendar_interval","1939–1930"),("calendar_interval","1930–1930"),("calendar_interval","1900–2026"),("calendar_interval","ca. 1930–1939"),("calendar_interval","0930–1939"),("calendar_interval","1930–39"),("calendar_interval","1930–1939 og 1943"),("calendar_interval","1930-1940?")]:
            with self.subTest(kind=kind,value=value):
                with self.assertRaises(ValueError):normalize(temporal("A",value,kind),local_retrieval=True)
        for v in ["1930-årene","1930–årene"]:
            self.assertEqual(reviewed_calendar_bounds({"kind":"calendar_decade","unit":"årstall","value_text":v}),(1930,1939))

    def test_exact_span_no_substrings_or_repeated_reports(self):
        for changed in ["11930-årene","1930-årene–1940","1930-årene og 1930-årene","1930-årene2","-1930-årene","2,1930-årene","1930-årene,5"]:
            r=temporal("A","1930-årene","calendar_decade")
            r["content"]["text"]=r["content"]["text"].replace("1930-årene",changed)
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):normalize(r,local_retrieval=True)

    def test_wrong_unit_or_kind_no_count_coercion(self):
        for k,v in [("unit","personer"),("kind","calendar_year"),("kind",[]) ,("value_text","1940-årene")]:
            r=temporal("A","1930-årene","calendar_decade")
            r["origin"]["local_editorial_summary"]["reviewed_source_report"][k]=v
            with self.assertRaises(ValueError):normalize(r,local_retrieval=True)

    def test_forged_relation_and_omission_fail_audit(self):
        out,cid=self.corpus(self.example("1943"));r=ask(out,cid,QUESTION,local_retrieval=True)
        rows,mode=load_index(out,cid,local_retrieval=True)
        with self.assertRaises(ValueError):verify(out)
        for change in [lambda x:x["calendar_relations"][0].update(relation="overlap"),lambda x:x.pop("calendar_relations"),lambda x:x["scoped_source_reports"][0]["value"].update(end_year=1943),lambda x:x["calendar_relations"][0].update(truth_verified=True),lambda x:x["grounded"]["calendar_relations"][0].update(relation="scope_not_comparable")]:
            q=copy.deepcopy(r);change(q)
            with self.assertRaises(ValueError):audit(q,rows,QUESTION,cid,mode)

    def test_single_reviewed_period_stays_direct_source_answer(self):
        r=self.query([temporal("A","1930-årene","calendar_decade")])
        self.assertEqual(r["status"],"grounded_answer")
        self.assertIn("1930-årene",r["answer"])
        self.assertNotIn("calendar_relations",r)

    def test_live_http_calendar_followups_preserve_all_evidence(self):
        out,cid=self.corpus(self.example("1935"))
        server=make_server(out,cid,port=0,local_retrieval=True);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def post(q,ctx=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=8)
            c.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
            resp=c.getresponse();result=json.loads(resp.read());c.close();self.assertEqual(resp.status,200);return result
        try:
            initial=post(QUESTION);ctx=initial["dialogue"]
            self.assertEqual(initial["calendar_relations"][0]["relation"],"overlap")
            for question in ["Overlapper tidsangivelsene?","Er periodene forenlige?","Hvilket år er riktig?","Vis kildene","Hvor stor er tallforskjellen?","Hvorfor er årstallene forskjellige?","Hva kan vi ikke slutte av disse to kildene?"]:
                r=post(question,ctx)
                self.assertEqual(r["calendar_relations"],initial["calendar_relations"])
                self.assertEqual(r["scoped_source_reports"],initial["scoped_source_reports"])
                self.assertEqual(r["evidence"],initial["evidence"])
                self.assertFalse(r["truth_verified"]);self.assertFalse(r["canonical_write"])
                self.assertEqual(len(r["reviewed_pair_limits"]),2)
                self.assertNotIn("source_report_difference",r);self.assertNotIn("source_report_range",r)
                ctx=r["dialogue"]
            bad=copy.deepcopy(ctx);bad["comparison_context"]["evidence_sha256"][0]="0"*64
            r=post("Vis kildene",bad)
            self.assertNotIn("calendar_relations",r);self.assertEqual(r["evidence"],[])
        finally:server.shutdown();server.server_close();t.join()
