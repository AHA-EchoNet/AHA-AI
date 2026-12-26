"""Calendar-year scope comparison is not a count conflict or date calculation."""
import copy,json,http.client,threading
from unittest import TestCase
from test_reviewed_source_reports import fixture
from knowledge import normalize
from freeze_corpus import freeze_local_retrieval,verify
from aha_assistant import ask,load_index
from answer_audit import audit
from aha_web import make_server
from pathlib import Path
from tempfile import TemporaryDirectory

QUESTION="Hvilke årstall oppgir kildene for den fiktive markedsplassen?"
YEAR_A="Fiktiv markedsplass, tradisjonens tidlige år"
YEAR_B="Fiktiv markedsplass, forordningens år"
def year(name,value,scope,alias=None,url=None):
    row=fixture(name,"1200",url=url)
    note=row["origin"]["local_editorial_summary"]
    fact="ku_test_calendar_scope_target"
    row.update(group_id=fact,canonical_fact_ids=[fact],title="Fiktiv markedsplass "+name)
    row["origin"]["claim_ids"]=[fact];note["source_claim_reference"]=fact
    note["reviewed_source_report"]={"scope":scope,"unit":"årstall","value_text":value,"kind":"calendar_year"}
    note["reviewed_questions"]=[QUESTION]
    note["reviewed_direct_questions"]=[QUESTION]
    if alias:
        note["reviewed_questions"].append(alias);note["reviewed_direct_questions"].append(alias)
    row["content"]["text"]=f"Kilde {name} oppgir året {value} for den avgrensede hendelsen. "+note["reviewed_limit"]
    return row

class CalendarScopeTests(TestCase):
    def corpus(self,rows):
        td=TemporaryDirectory();self.addCleanup(td.cleanup);d=Path(td.name)
        p=d/"notes.jsonl";p.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows))
        o=d/"frozen";f=freeze_local_retrieval([p],o)
        return o,f["corpus_id"]
    def test_distinct_year_scopes_keep_both_but_make_no_conflict(self):
        out,cid=self.corpus([year("A","1272",YEAR_A),year("B","1273",YEAR_B)])
        result=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(result["status"],"grounded_scoped_reports")
        self.assertIsNone(result["answer"])
        self.assertNotIn("source_report_values",result)
        self.assertEqual([(x["scope"],x["value"]) for x in result["scoped_source_reports"]],[(YEAR_A,1272),(YEAR_B,1273)])
        self.assertEqual(result["answer_audit"]["kind"],"source_scope_comparison")
        self.assertFalse(result["answer_audit"]["factual_truth_verified"])
        with self.assertRaises(ValueError):verify(out)
        rows,mode=load_index(out,cid,local_retrieval=True)
        for mutate in (lambda r:r["scoped_source_reports"][0].update(scope=YEAR_B),
                       lambda r:r["scoped_source_reports"][0].update(value=1273),
                       lambda r:r["evidence"].pop(),
                       lambda r:r.update(answer="1272"),
                       lambda r:r.update(source_report_values=r["scoped_source_reports"])):
            forged=copy.deepcopy(result);mutate(forged)
            with self.assertRaises(ValueError):audit(forged,rows,QUESTION,cid,mode)
    def test_single_exact_question_does_not_lose_scope(self):
        alias="Når daterer kilde A den fiktive hendelsen?"
        out,cid=self.corpus([year("A","1272",YEAR_A,alias),year("B","1273",YEAR_B)])
        result=ask(out,cid,alias,local_retrieval=True)
        self.assertEqual(result["status"],"grounded_answer")
        self.assertEqual(result["answer"],"Kilde A oppgir året 1272 for den avgrensede hendelsen.")
    def test_guard_rejects_wrong_type_scope_same_doc_and_competing_records(self):
        for b in [year("B","1273",YEAR_A),year("B","1273",YEAR_B,url="https://example.org/doc-A"),fixture("B","1273"),year("B","1273",YEAR_B)]:
            if b["origin"]["local_editorial_summary"].get("reviewed_source_report",{}).get("scope")==YEAR_B and b["source"]["url"]!="https://example.org/doc-A":
                fact="ku_other_topic";b["canonical_fact_ids"]=[fact];b["group_id"]=fact;b["origin"]["claim_ids"]=[fact];b["origin"]["local_editorial_summary"]["source_claim_reference"]=fact
            # Ensure third count competes for exactly the same question.
            n=b["origin"]["local_editorial_summary"];n["reviewed_questions"]=[QUESTION];n["reviewed_direct_questions"]=[QUESTION]
            out,cid=self.corpus([year("A","1272",YEAR_A),b])
            result=ask(out,cid,QUESTION,local_retrieval=True)
            self.assertEqual(result["status"],"ambiguous")
            self.assertNotIn("scoped_source_reports",result)
    def test_reject_forged_or_non_calendar_span(self):
        for mutate in (
            lambda r:r["origin"]["local_editorial_summary"]["reviewed_source_report"].update(kind="unknown"),
            lambda r:r["origin"]["local_editorial_summary"]["reviewed_source_report"].update(value_text="1273"),
            lambda r:r["origin"]["local_editorial_summary"]["reviewed_source_report"].update(unit="mennesker"),
            lambda r:r["origin"]["local_editorial_summary"]["reviewed_source_report"].pop("kind"),
            lambda r:r["content"].update(text=r["content"]["text"].replace("1272","11272")),
            lambda r:r["content"].update(text=r["content"]["text"].replace("1272","12720")),
            lambda r:r["content"].update(text=r["content"]["text"].replace("1272","1272 og 1272")),
            lambda r:r["content"].update(text=r["content"]["text"].replace("1272","1272-1273")),
            lambda r:r["content"].update(text=r["content"]["text"].replace("1272","1272,5")),
        ):
            row=year("A","1272",YEAR_A);mutate(row)
            with self.assertRaises(ValueError):normalize(row,local_retrieval=True)
    def test_live_followup_preserves_all_year_sources_without_arithmetic(self):
        out,cid=self.corpus([year("A","1272",YEAR_A),year("B","1273",YEAR_B)])
        server=make_server(out,cid,port=0,local_retrieval=True);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def post(q,ctx=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=8)
            c.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
            resp=c.getresponse();result=json.loads(resp.read());c.close();self.assertEqual(resp.status,200);return result
        try:
            initial=post(QUESTION);ctx=initial["dialogue"]
            self.assertEqual(initial["status"],"grounded_scoped_reports");self.assertTrue(ctx["comparison_context"]["scoped_year_reports"])
            for q in ["Hva kan vi ikke slutte av disse to kildene?","Vis kildene","Hvor stor er tallforskjellen?","Hvorfor er de to tallene forskjellige?","Hvorfor er årstallene forskjellige?","Er kildene motstridende?","Hvilket år er riktig?"]:
                result=post(q,ctx);self.assertEqual(result["evidence"],initial["evidence"])
                self.assertEqual(result["scoped_source_reports"],initial["scoped_source_reports"])
                self.assertNotIn("source_report_difference",result);self.assertNotIn("source_report_range",result)
                self.assertFalse(result["truth_verified"]);self.assertEqual(len(result["reviewed_pair_limits"]),2)
                ctx=result["dialogue"]
            bad=copy.deepcopy(ctx);bad["comparison_context"]["evidence_sha256"][0]="0"*64
            forged=post("Vis kildene",bad);self.assertNotIn("scoped_source_reports",forged);self.assertEqual(forged["evidence"],[])
        finally:server.shutdown();server.server_close();t.join()
