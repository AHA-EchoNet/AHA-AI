import copy
import http.client
import json
from pathlib import Path
import shutil
import tempfile
import threading
import unittest

from aha_assistant import ask
from aha_web import make_server
from freeze_corpus import freeze
from knowledge import split_for

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"
SOURCE_ROWS=(
    ("packing","Vaktlogg Pakkhuset","Åsa åpnet esken. Rune lukket døren."),
    ("workshop","Vaktlogg Verkstedet","Iver åpna kassen. Runa hentet koppen."),
)


def make_corpus(root, records=SOURCE_ROWS):
    demonstration=[json.loads(line) for line in DEMO.read_text(encoding="utf-8").splitlines()]
    place=next(row for row in demonstration if row["kind"]=="place")
    ballast=[row for row in demonstration if split_for(row["group_id"])!="train"]
    source=[]
    for i,(key,title,body) in enumerate(records):
        row=copy.deepcopy(place)
        group=next(g for j in range(500) if split_for(g:=f"finder:{i}:{j}")=="train")
        row.update(id=key,title=title,group_id=group,
                   origin={"record_key":f"demo:finder:{key}","claim_ids":[f"demo:{key}"]},
                   content={"text":body})
        source.append(row)
    path=root/"synthetic-sources.jsonl"
    path.write_text("".join(json.dumps(row,ensure_ascii=False)+"\n" for row in [*source,*ballast]),
                    encoding="utf-8")
    out=root/"corpus"
    cid=freeze([path],out,demo=True)["corpus_id"]
    shutil.rmtree(out/"trainer")
    shutil.rmtree(out/"evaluation")
    return out,cid


class SourceFinderTests(unittest.TestCase):
    def test_scope_finds_the_source_and_exact_quote_without_a_record_id(self):
        with tempfile.TemporaryDirectory() as d:
            out,cid=make_corpus(Path(d))
            r=ask(out,cid,"Hvem åpnet?",True,topic="Pakkhuset")
            self.assertEqual((r["status"],r["answer"]),("grounded_answer","Åsa"))
            self.assertEqual(r["grounded"]["action_candidates"],1)
            item,=r["evidence"]
            self.assertEqual((item["record_id"],item["quote"]),("packing","Åsa åpnet esken."))
            self.assertEqual(item["citations"][0]["origin"]["record_key"],"demo:finder:packing")
            # A spelling variant in the other source participates in selection.
            r=ask(out,cid,"Hvem åpnet?",True,topic="Verkstedet")
            self.assertEqual((r["status"],r["answer"]),("grounded_answer","Iver"))

    def test_scope_free_query_can_work_but_conflicting_sources_never_guess(self):
        with tempfile.TemporaryDirectory() as d:
            out,cid=make_corpus(Path(d))
            unique=ask(out,cid,"Hvem lukket?",True)
            self.assertEqual(unique["answer"],"Rune")
            def refuse(_):
                self.fail("A draft cannot answer an ambiguous fact query")
            r=ask(out,cid,"Hvem åpna?",True,limit=1,predict=refuse,token_budget=lambda _:True)
            self.assertEqual(r["status"],"ambiguous")
            self.assertIsNone(r["answer"])
            self.assertEqual(len(r["grounded"]["candidates"]),2)
            self.assertNotIn("experimental_generation",r)
            r=ask(out,cid,"Hvem vasket?",True)
            self.assertEqual((r["status"],r["answer"]),("not_in_source",None))

    def test_possible_unparsed_source_blocks_a_lone_supported_answer(self):
        with tempfile.TemporaryDirectory() as d:
            rows=SOURCE_ROWS[:1]+(
                ("unparsed","Lagerets særlogg","Signe sa at Tor åpnet skuffen mens hun ventet."),
                ("decoy","Lagerets skilt","Velkommen til dagens oppslag."),
            )
            out,cid=make_corpus(Path(d),rows)
            r=ask(out,cid,"Hvem åpnet?",True)
            self.assertEqual(r["status"],"needs_review")
            self.assertIsNone(r["answer"])
            self.assertEqual(r["evidence"],[])
            self.assertEqual(r["grounded"]["action_candidates"],2)

    def test_repeated_answer_text_is_not_an_identity_match(self):
        with tempfile.TemporaryDirectory() as d:
            out,cid=make_corpus(Path(d),SOURCE_ROWS[:1]+(
                ("later","Ny vaktlogg","Åsa åpnet kassen. Runa hentet koppen."),
            ))
            r=ask(out,cid,"Hvem åpnet?",True)
            self.assertEqual(r["status"],"ambiguous")
            self.assertIsNone(r["answer"])
            self.assertEqual(r["evidence"],[])

    def test_time_scope_is_not_ignored_and_topic_words_must_all_match(self):
        with tempfile.TemporaryDirectory() as d:
            out,cid=make_corpus(Path(d),(
                ("limit","Vaktlogg Pakkhuset","Åsa åpnet ikke esken før pausen. Rune lukket døren."),
                ("plain","Vaktlogg Verkstedet","Iver åpnet ikke kassen. Runa hentet koppen."),
            ))
            r=ask(out,cid,"Hvem åpnet ikke?",True)
            self.assertEqual(r["status"],"needs_review")
            self.assertIsNone(r["answer"])
            self.assertIn("time_scope_required",[c.get("reason") for c in r["grounded"]["candidates"]])
            self.assertEqual(ask(out,cid,"Hvem åpnet ikke?",True,topic="Verkstedet")["answer"],"Iver")
            self.assertEqual(ask(out,cid,"Hvem åpnet ikke?",True,topic="Vaktlogg Broen")["status"],
                             "not_in_source")

    def test_finder_cannot_use_a_changed_index(self):
        with tempfile.TemporaryDirectory() as d:
            out,cid=make_corpus(Path(d))
            with (out/"retrieval"/"search.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError,"checksum"):
                ask(out,cid,"Hvem åpnet?",True,topic="Pakkhuset")

    def test_loopback_endpoint_honors_topic_and_content_guards(self):
        with tempfile.TemporaryDirectory() as d:
            out,cid=make_corpus(Path(d))
            with make_server(out,cid,True,port=0) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                def post(topic):
                    with_request={"question":"Hvem åpnet?","topic":topic}
                    c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=4)
                    try:
                        c.request("POST","/api/ask",json.dumps(with_request),
                                  {"Content-Type":"application/json","X-AHA-Request":"1"})
                        res=c.getresponse()
                        return res.status,json.loads(res.read())
                    finally:
                        c.close()
                try:
                    status,r=post("Pakkhuset")
                    self.assertEqual((status,r["answer"]),(200,"Åsa"))
                    self.assertEqual(post("")[1]["status"],"ambiguous")
                    self.assertEqual(post([])[0],400)
                finally:
                    server.shutdown()
                    thread.join()
