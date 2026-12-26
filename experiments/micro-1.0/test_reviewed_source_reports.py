"""Exact bounded local source-report disagreements; no truth or corpus activation."""
import copy
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from knowledge import LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH, normalize
from freeze_corpus import freeze_local_retrieval, verify
from aha_assistant import ask, load_index
from aha_web import make_server
from answer_audit import audit
from role_find import REVIEWED_REPORT_CONFLICT_SELECTOR

QUESTION="Hvor mange besøkende oppgir kildene for den fiktive åpningen?"
FACT="ku_test_existing_report_target"
SCOPE="Fiktiv åpning 2025, registrert antall besøkende"
def fixture(name,value,url=None,scope=SCOPE,unit="besøkende"):
    limit="Notatet avgjør ikke hvilken registreringsmetode som er mest presis."
    prefix=f"Kilde {name} oppgir {value} {unit}."
    return {"id":name,"kind":"subject","language":"nb","title":"Fiktiv åpning "+name,
        "group_id":FACT,"canonical_fact_ids":[FACT],"approved":True,"public_content":True,
        "use_scope":LOCAL_RETRIEVAL_SCOPE,"authorization":dict(LOCAL_RETRIEVAL_AUTH),
        "source":{"url":url or f"https://example.org/doc-{name}","revision":"test only",
                  "rights":"original synthetic text","reviewer":"synthetic fixture"},
        "content":{"text":prefix+" "+limit},"origin":{"trace_type":"claim_supported",
         "claim_ids":[FACT],"record_key":"fixture:"+name,"local_editorial_summary":{
            "note_type":"original_editorial_summary","source_locator":"synthetic data source",
            "source_claim_reference":FACT,"reviewed_paragraph":True,"reviewed_limit":limit,
            "reviewed_questions":[QUESTION],"reviewed_direct_questions":[QUESTION],
            "reviewed_source_report":{"scope":scope,"unit":unit,"value_text":value}}}}
class SourceReportTests(unittest.TestCase):
    def corpus(self,rows):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        f=root/"notes.jsonl";f.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n"for r in rows));out=root/"frozen"
        return out,freeze_local_retrieval([f],out)["corpus_id"]
    def test_report_disagreement_is_audited_with_both_sources_not_an_answer(self):
        out,cid=self.corpus([fixture("A","1 200"),fixture("B","1 180")])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"grounded_conflict");self.assertIsNone(r["answer"])
        self.assertEqual(r["grounded"]["method"],REVIEWED_REPORT_CONFLICT_SELECTOR)
        self.assertEqual([x["value"]for x in r["source_report_values"]],[1200,1180])
        self.assertEqual(len(r["evidence"]),2)
        self.assertFalse(r["answer_audit"]["factual_truth_verified"])
        self.assertTrue(r["answer_audit"]["extraction_replayed"])
        rows,mode=load_index(out,cid,local_retrieval=True)
        forged=copy.deepcopy(r);forged["source_report_values"][0]["value"]=1800
        with self.assertRaises(ValueError):audit(forged,rows,QUESTION,cid,mode)
        with self.assertRaises(ValueError):verify(out)
    def test_only_same_explicit_scope_unit_target_and_different_sources(self):
        for i,b in enumerate([
            fixture("B","1 180",scope="En annen hypotetisk åpning 2026"),
            fixture("B","1 180",unit="solgte billetter"),
            fixture("B","1 200"),fixture("B","1 180",url="https://example.org/doc-A"),
            fixture("B","1 180")]):
            if i==4:
                b["canonical_fact_ids"]=["ku_test_another_target"];b["group_id"]="ku_test_another_target"
                b["origin"]["claim_ids"]=["ku_test_another_target"];b["origin"]["local_editorial_summary"]["source_claim_reference"]="ku_test_another_target"
            out,cid=self.corpus([fixture("A","1 200"),b])
            r=ask(out,cid,QUESTION,local_retrieval=True)
            self.assertNotEqual(r["status"],"grounded_conflict")
            self.assertNotIn("source_report_values",r)
    def test_equivalent_format_and_third_competitor_do_not_create_conflict(self):
        out,cid=self.corpus([fixture("A","1 200"),fixture("B","1200")])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertNotIn("source_report_values",r)
        c=fixture("C","1 150")
        c["origin"]["local_editorial_summary"].pop("reviewed_source_report")
        out,cid=self.corpus([fixture("A","1 200"),fixture("B","1 180"),c])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"ambiguous")
        self.assertIsNone(r["answer"])
    def test_without_annotations_competing_answers_still_ambiguous(self):
        b=fixture("B","1 180")
        b["origin"]["local_editorial_summary"].pop("reviewed_source_report")
        out,cid=self.corpus([fixture("A","1 200"),b])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"ambiguous");self.assertIsNone(r["answer"])
    def test_invalid_report_spans_and_scope_rejected(self):
        for mutate in (
            lambda a:a["origin"]["local_editorial_summary"]["reviewed_source_report"].update(value_text="1 201"),
            lambda a:a["origin"]["local_editorial_summary"]["reviewed_source_report"].update(unit="personer"),
            lambda a:a["origin"]["local_editorial_summary"]["reviewed_source_report"].update(scope=""),
            lambda a:a["origin"]["local_editorial_summary"].pop("reviewed_direct_questions"),
            lambda a:a["origin"]["local_editorial_summary"]["reviewed_source_report"].update(value_text="200"),
            lambda a:a["origin"]["local_editorial_summary"]["reviewed_source_report"].update(extra="inferred"),
            lambda a:a["content"].update(text=a["content"]["text"].replace("1 200","-1 200")),
            lambda a:a["content"].update(text=a["content"]["text"].replace("1 200","1,1 200")),
        ):
            a=fixture("A","1 200");mutate(a)
            with self.assertRaises(ValueError):normalize(a,local_retrieval=True)
    def test_single_report_remains_exact_source_answer_and_new_question_abstains(self):
        out,cid=self.corpus([fixture("A","1 200")])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"grounded_answer")
        self.assertEqual(r["answer"],"Kilde A oppgir 1 200 besøkende.")
        unsupported=ask(out,cid,"Hvor mange besøkende kom i 2024?",local_retrieval=True)
        self.assertIsNone(unsupported["answer"])
    def test_local_http_replay_difference_limits_and_forged_context(self):
        out,cid=self.corpus([fixture("A","1 200"),fixture("B","1 180")])
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,context=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=7)
            c.request("POST","/api/ask",json.dumps({"question":q,"dialogue":context or {}}),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
            r=c.getresponse();result=json.loads(r.read());c.close();return r.status,result
        try:
            status,initial=post(QUESTION);self.assertEqual(status,200)
            self.assertTrue(initial["dialogue"]["comparison_context"]["report_conflict"])
            status,diff=post("Hvor stor er tallforskjellen?",initial["dialogue"]);self.assertEqual(status,200)
            self.assertEqual(diff["source_report_difference"]["absolute_difference"],20)
            self.assertFalse(diff["truth_verified"]);self.assertEqual(diff["evidence"],initial["evidence"])
            status,limits=post("Hva kan vi ikke slutte av disse to kildene?",diff["dialogue"]);self.assertEqual(status,200)
            self.assertEqual(len(limits["reviewed_pair_limits"]),2);self.assertEqual(limits["evidence"],initial["evidence"])
            status,source=post("Vis kildene",limits["dialogue"]);self.assertEqual(status,200)
            self.assertEqual(source["source_report_values"],initial["source_report_values"])
            bad=copy.deepcopy(initial["dialogue"]);bad["comparison_context"]["evidence_sha256"][0]="0"*64
            status,res=post("Hvor stor er tallforskjellen?",bad)
            self.assertEqual(status,200);self.assertNotIn("source_report_difference",res);self.assertEqual(res["evidence"],[])
        finally:server.shutdown();server.server_close();thread.join()
    def test_complete_three_report_group_keeps_all_sources_and_rejects_partial_replay(self):
        rows=[fixture("A","1 200"),fixture("B","1 180"),fixture("C","1 450")]
        out,cid=self.corpus(rows)
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,context=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=7)
            c.request("POST","/api/ask",json.dumps({"question":q,"dialogue":context or {} }),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
            r=c.getresponse();result=json.loads(r.read());c.close()
            self.assertEqual(r.status,200);return result
        try:
            initial=post(QUESTION)
            self.assertEqual(initial["status"],"grounded_conflict")
            self.assertIsNone(initial["answer"])
            self.assertEqual(len(initial["dialogue"]["comparison_context"]["evidence_sha256"]),3)
            self.assertEqual([x["value"]for x in initial["source_report_values"]],[1200,1180,1450])
            self.assertEqual(initial["answer_audit"]["source_count"],3)
            ranged=post("Hvor stor er tallforskjellen?",initial["dialogue"])
            self.assertNotIn("source_report_difference",ranged)
            self.assertEqual(ranged["source_report_range"]["range"],270)
            self.assertFalse(ranged["source_report_range"]["truth_verified"])
            self.assertEqual(ranged["evidence"],initial["evidence"])
            limits=post("Hva kan vi ikke slutte av disse kildene?",ranged["dialogue"])
            self.assertEqual(len(limits["reviewed_source_limits"]),3)
            self.assertEqual(limits["evidence"],initial["evidence"])
            replay=post("Vis kildene",limits["dialogue"])
            self.assertEqual(replay["source_report_values"],initial["source_report_values"])
            cause=post("Hvorfor er de tre tallene forskjellige?",replay["dialogue"])
            self.assertEqual(cause["source_report_investigation"]["status"],"unresolved")
            self.assertTrue(cause["source_report_investigation"]["hypotheses_not_confirmed"])
            self.assertEqual(cause["evidence"],initial["evidence"])
            self.assertIsNone(cause["answer"])
            directional=post("Hvor mye større?",cause["dialogue"])
            self.assertNotIn("source_report_range",directional)
            bad=copy.deepcopy(replay["dialogue"]);bad["comparison_context"]["evidence_sha256"].pop()
            rejected=post("Vis kildene",bad)
            self.assertNotIn("source_report_values",rejected);self.assertEqual(rejected["evidence"],[])
        finally:server.shutdown();server.server_close();thread.join()
        indexed,mode=load_index(out,cid,local_retrieval=True)
        pure=ask(out,cid,QUESTION,local_retrieval=True)
        altered=copy.deepcopy(pure);altered["evidence"].pop();altered["source_report_values"].pop()
        with self.assertRaises(ValueError):audit(altered,indexed,QUESTION,cid,mode)
    def test_group_stops_on_duplicate_source_scope_or_excess_records(self):
        for rows in [
            [fixture("A","1200"),fixture("B","1180"),fixture("C","1450",url="https://example.org/doc-A")],
            [fixture("A","1200"),fixture("B","1180"),fixture("C","1450",scope="Annen åpning på annet sted")],
            [fixture(str(i),str(1000+i))for i in range(9)],
            [fixture("A","1200"),fixture("B","1 200"),fixture("C","1200")],
        ]:
            out,cid=self.corpus(rows)
            res=ask(out,cid,QUESTION,local_retrieval=True)
            self.assertEqual(res["status"],"ambiguous")
            self.assertNotIn("source_report_values",res)
    def test_two_agree_but_third_disagrees_without_majority_truth(self):
        out,cid=self.corpus([fixture("A","1200"),fixture("B","1 200"),fixture("C","1450")])
        res=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(res["status"],"grounded_conflict")
        self.assertEqual(len(res["source_report_values"]),3)
        self.assertIsNone(res["answer"])
        self.assertFalse(res["answer_audit"]["factual_truth_verified"])
if __name__=="__main__":unittest.main()
