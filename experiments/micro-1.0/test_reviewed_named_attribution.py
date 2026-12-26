"""Synthetic source identity and role/attribution regression, no factual approval."""
import copy,http.client,json,threading,unittest
from knowledge import normalize
from aha_assistant import ask,load_index
from aha_web import make_server
from answer_audit import audit
import test_reviewed_source_reports as fixture_module
fixture=fixture_module.fixture
Q="Hvem oppgir kildene som utfører av den fiktive skulpturen?"
S="Fiktiv skulptur 1920, utførelse av hele steinarbeidet"
def named(label,value,scope=S,url=None):
    r=fixture(label,"1200",url=url,scope=scope)
    n=r["origin"]["local_editorial_summary"]
    n.update(reviewed_questions=[Q],reviewed_direct_questions=[Q],
             reviewed_source_report={"scope":scope,"unit":"oppgitt utfører","kind":"named_attribution","value_text":value})
    r["content"]["text"]=f"Kilde {label} oppgir {value} som utfører. "+n["reviewed_limit"]
    return r
class AttributionTests(unittest.TestCase):
    corpus=fixture_module.SourceReportTests.corpus
    def test_distinct_explicit_attributions_without_truth_claim(self):
        out,cid=self.corpus([named("A","Ola Berg"),named("B","Eva Lien og Per Dahl")])
        r=ask(out,cid,Q,local_retrieval=True)
        self.assertEqual(r["status"],"grounded_conflict")
        self.assertEqual([x["value_text"] for x in r["source_report_values"]],["Ola Berg","Eva Lien og Per Dahl"])
        self.assertIn("navngir ulike utførere",r["message"]);self.assertIsNone(r["answer"])
        self.assertFalse(r["answer_audit"]["factual_truth_verified"])
        rows,mode=load_index(out,cid,local_retrieval=True)
        forged=copy.deepcopy(r);forged["source_report_values"][0]["value_text"]="Annen Person"
        with self.assertRaises(ValueError):audit(forged,rows,Q,cid,mode)
    def test_partial_or_reordered_name_sets_are_not_conflict(self):
        for v in ["Eva Lien","Per Dahl og Eva Lien"]:
            out,cid=self.corpus([named("A","Eva Lien og Per Dahl"),named("B",v)])
            self.assertNotIn("source_report_values",ask(out,cid,Q,local_retrieval=True))
    def test_not_same_scope_or_same_url(self):
        for b in [named("B","Eva Lien",scope="Fiktiv skulptur 1920, utforming av leiremodell"),
                  named("B","Eva Lien",url="https://example.org/doc-A")]:
            out,cid=self.corpus([named("A","Ola Berg"),b])
            self.assertNotIn("source_report_values",ask(out,cid,Q,local_retrieval=True))
    def test_reject_unbound_names_and_forged_numeric_labels(self):
        for v in ["Ola", "Ola Berg og Ola Berg","1200","Annen Person","Ola Berg var utfører"]:
            r=named("A","Ola Berg")
            r["origin"]["local_editorial_summary"]["reviewed_source_report"]["value_text"]=v
            with self.assertRaises(ValueError,msg=v):normalize(r,local_retrieval=True)
    def test_http_replay_limits_cause_and_numeric_abstention(self):
        out,cid=self.corpus([named("A","Ola Berg"),named("B","Eva Lien")])
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,context=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=7)
            c.request("POST","/api/ask",json.dumps({"question":q,"dialogue":context or {}}),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
            r=c.getresponse();res=json.loads(r.read());c.close();self.assertEqual(r.status,200);return res
        try:
            a=post(Q);self.assertEqual(a["status"],"grounded_conflict")
            b=post("Hvorfor oppgir kildene forskjellige navn?",a["dialogue"])
            self.assertEqual(b["source_report_investigation"]["status"],"unresolved")
            self.assertIn("samtidige dokumenter",b["source_report_investigation"]["evidence_to_seek"])
            self.assertEqual(b["evidence"],a["evidence"])
            c=post("Hva kan vi ikke slutte av disse to kildene?",b["dialogue"]);self.assertEqual(len(c["reviewed_pair_limits"]),2)
            d=post("Vis kildene",c["dialogue"]);self.assertEqual(d["source_report_values"],a["source_report_values"])
            e=post("Hvor stor er tallforskjellen?",d["dialogue"]);self.assertNotIn("source_report_difference",e);self.assertNotIn("source_report_range",e)
            bad=copy.deepcopy(d["dialogue"]);bad["comparison_context"]["evidence_sha256"][0]="0"*64
            f=post("Vis kildene",bad);self.assertEqual(f["evidence"],[])
        finally:server.shutdown();server.server_close();thread.join()
