"""Strict explicit Norwegian century reports, synthetic review fixtures only."""
import copy,json,http.client,threading
import test_reviewed_calendar_intervals as intervals
from test_reviewed_calendar_intervals import temporal
from test_reviewed_year_scopes import QUESTION,YEAR_A,YEAR_B
from knowledge import reviewed_calendar_bounds,normalize
from aha_assistant import ask,load_index
from answer_audit import audit
from freeze_corpus import verify
from aha_web import make_server
from unittest import TestCase

class CalendarCenturyTests(TestCase):
    corpus=intervals.CalendarIntervalTests.corpus
    query=intervals.CalendarIntervalTests.query
    check_relation=intervals.CalendarIntervalTests.check_relation
    def example(self,value="1671",scope=YEAR_A):
        return [temporal("A","1700-tallet","calendar_century"),temporal("B",value,"calendar_year",scope)]

    def test_century_boundaries_inclusive(self):
        for value,relation in [("1699","non_overlap"),("1700","overlap"),("1753","overlap"),("1799","overlap"),("1800","non_overlap")]:
            with self.subTest(value=value):
                r=self.check_relation(self.example(value),relation)
                self.assertEqual(r["scoped_source_reports"][0]["value"],{"start_year":1700,"end_year":1799})
                self.assertEqual(r["scoped_source_reports"][0]["value_text"],"1700-tallet")

    def test_century_and_other_periods_pairwise(self):
        r=self.query([temporal("A","1700-tallet","calendar_century"),temporal("B","1790-årene","calendar_decade"),temporal("C","1797–1801","calendar_interval"),temporal("D","1800-tallet","calendar_century")])
        self.assertEqual([x["relation"] for x in r["calendar_relations"]],["overlap","overlap","non_overlap","overlap","non_overlap","overlap"])
        self.assertEqual(len(r["evidence"]),4)
        self.assertFalse(r["answer_audit"]["factual_truth_verified"])

    def test_distinct_scope_not_comparable(self):
        self.check_relation(self.example("1671",YEAR_B),"scope_not_comparable")

    def test_strict_century_literal(self):
        for v in ["1700-tallet","1700–tallet","1000-tallet","9900-tallet"]:
            b=reviewed_calendar_bounds({"kind":"calendar_century","unit":"årstall","value_text":v})
            self.assertEqual(b,(int(v[:4]),int(v[:4])+99))
        for v in ["1750-tallet","1700","1700-årene","17. århundre","det attende århundret","ca. 1700-tallet","tidlig 1700-tallet","1700- eller 1800-tallet","1700-tallet?","0700-tallet","1700 tallet","1700—tallet","1700-tallet f.Kr.","-1700-tallet","1700–1799"]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                normalize(temporal("A",v,"calendar_century"),local_retrieval=True)

    def test_no_substring_or_repeated_exact_span(self):
        for v in ["11700-tallet","1700-tallet2","1700-tallet–1800","1700-tallet og 1700-tallet","-1700-tallet","2,1700-tallet","1700-tallet,5"]:
            row=temporal("A","1700-tallet","calendar_century")
            row["content"]["text"]=row["content"]["text"].replace("1700-tallet",v)
            with self.subTest(v=v),self.assertRaises(ValueError):
                normalize(row,local_retrieval=True)

    def test_wrong_kind_and_unit_rejected(self):
        for kind,unit in [("calendar_year","årstall"),("calendar_decade","årstall"),("calendar_century","personer"),("calendar_interval","årstall")]:
            row=temporal("A","1700-tallet","calendar_century");row["origin"]["local_editorial_summary"]["reviewed_source_report"].update(kind=kind,unit=unit)
            with self.assertRaises(ValueError):normalize(row,local_retrieval=True)

    def test_same_url_and_mixed_competitor(self):
        a,b=self.example()
        b["source"]["url"]=a["source"]["url"]
        self.assertEqual(self.query([a,b])["status"],"ambiguous")
        a,b=self.example();b["origin"]["local_editorial_summary"].pop("reviewed_source_report")
        self.assertNotIn("calendar_relations",self.query([a,b]))

    def test_single_source_preserves_literal(self):
        r=self.query([temporal("A","1700-tallet","calendar_century")])
        self.assertEqual(r["status"],"grounded_answer");self.assertIn("1700-tallet",r["answer"])
        self.assertNotIn("calendar_relations",r)

    def test_tampered_bounds_relations_and_kind_rejected(self):
        out,cid=self.corpus(self.example())
        result=ask(out,cid,QUESTION,local_retrieval=True)
        rows,mode=load_index(out,cid,local_retrieval=True)
        with self.assertRaises(ValueError):verify(out)
        for change in [lambda x:x["scoped_source_reports"][0]["value"].update(end_year=1800),lambda x:x["scoped_source_reports"][0].update(kind="calendar_decade"),lambda x:x["calendar_relations"][0].update(relation="overlap"),lambda x:x.pop("calendar_relations")]:
            r=copy.deepcopy(result);change(r)
            with self.assertRaises(ValueError):audit(r,rows,QUESTION,cid,mode)

    def test_http_conversation_retains_full_century_context(self):
        out,cid=self.corpus(self.example())
        server=make_server(out,cid,port=0,local_retrieval=True);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def post(q,ctx=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=8)
            c.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
            resp=c.getresponse();r=json.loads(resp.read());c.close();self.assertEqual(resp.status,200);return r
        try:
            initial=post(QUESTION);ctx=initial["dialogue"]
            self.assertEqual(initial["calendar_relations"][0]["relation"],"non_overlap")
            for q in ["Hvorfor er årstallene forskjellige?","Vis kildene","Hvilket år er riktig?","Hva kan vi ikke slutte av disse to kildene?"]:
                r=post(q,ctx);self.assertEqual(r["evidence"],initial["evidence"]);self.assertEqual(r["scoped_source_reports"],initial["scoped_source_reports"]);self.assertEqual(r["calendar_relations"],initial["calendar_relations"]);self.assertFalse(r["truth_verified"]);self.assertFalse(r["canonical_write"]);ctx=r["dialogue"]
            bad=copy.deepcopy(ctx);bad["comparison_context"]["evidence_sha256"][0]="0"*64
            r=post("Vis kildene",bad);self.assertNotIn("calendar_relations",r);self.assertEqual(r["evidence"],[])
        finally:server.shutdown();server.server_close();t.join()
