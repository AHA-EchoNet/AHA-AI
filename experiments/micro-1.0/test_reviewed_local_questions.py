"""Exact reviewed local questions remain source-bound, not inferred model answers."""
import copy
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from aha_web import make_server
from freeze_corpus import freeze_local_retrieval
from aha_assistant import ask
from knowledge import normalize, LOCAL_RETRIEVAL_SCOPE, LOCAL_RETRIEVAL_AUTH
from role_find import REVIEWED_QUESTION_SELECTOR, reviewed_question_match

QUESTION="Hva undersøkte den fiktive Byplanstudien?"
TITLE="Fiktiv byplanstudie"

def fixture(suffix="one",title=TITLE,question=QUESTION):
    claim="synthetic:"+suffix
    return dict(id="synthetic:"+suffix,kind="subject",language="nb",title=title,
                group_id="synthetic:"+suffix,canonical_fact_ids=[claim],
                approved=True,public_content=True,use_scope=LOCAL_RETRIEVAL_SCOPE,
                authorization=dict(LOCAL_RETRIEVAL_AUTH),
                source=dict(url="https://github.com/Paradispartiet/History-Go/blob/"+"a"*40+"/data/fagverk/test/"+suffix+".json",revision="test",
                            rights="synthetic fixture",reviewer="test fixture"),
                origin=dict(record_key="concept:"+suffix,trace_type="concept_definition",claim_ids=[],
                            local_editorial_summary=dict(note_type="original_editorial_summary",
                              source_locator="synthetic example",source_claim_reference=claim,reviewed_questions=[question])),
                content=dict(text=f"Den fiktive byplanstudien {suffix} beskriver parker og torg."))

class ReviewedQuestionsTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def corpus(self,rows,name="local"):
        path=self.root/(name+".jsonl")
        path.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
        out=self.root/name
        return out,freeze_local_retrieval([path],out)["corpus_id"]
    def test_exact_reviewed_question_and_boundary(self):
        row=fixture();out,cid=self.corpus([row])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"grounded_answer")
        self.assertEqual(r["answer"],row["content"]["text"])
        self.assertEqual(r["grounded"]["method"],REVIEWED_QUESTION_SELECTOR)
        self.assertTrue(r["answer_audit"]["extraction_replayed"])
        self.assertIn(QUESTION,r["evidence"][0]["citations"][0]["origin"]["local_editorial_summary"]["reviewed_questions"])
        for question in [QUESTION.upper(),QUESTION[:-1],"  "+QUESTION+"  "]:
            self.assertEqual(ask(out,cid,question,local_retrieval=True)["answer"],r["answer"])
        for question in ["Hva beviste den fiktive Byplanstudien?","Hva undersøkte den fiktive Byplanstudien i 2025?","Hva undersøkte den andre fiktive Byplanstudien?"]:
            self.assertIsNone(ask(out,cid,question,local_retrieval=True)["answer"])
    def test_reviewed_direct_prefix_preserves_qualifiers_and_documentation(self):
        from role_find import extract_answer
        from answer_audit import audit
        from aha_assistant import load_index
        first="Hva undersøkte den fiktive parkanalysen?"
        second="Hva beskriver den fiktive parkanalysen?"
        a=fixture("direct","Fiktiv parkanalyse",first)
        prefix="Analysen gjelder to parker i den valgte bydelen. Den fastslår bare registrerte besøk i april."
        limit="Materialet kan ikke brukes som bevis for alle bydeler."
        a["content"]["text"]=prefix+" "+limit
        note=a["origin"]["local_editorial_summary"]
        note.update(reviewed_paragraph=True,reviewed_limit=limit,
                    reviewed_questions=[first,second],reviewed_direct_questions=[first])
        out,cid=self.corpus([a])
        result=ask(out,cid,first,local_retrieval=True)
        self.assertEqual(result["status"],"grounded_answer")
        self.assertEqual(result["answer"],prefix)
        self.assertEqual(result["evidence"][0]["quote"],a["content"]["text"])
        self.assertEqual(result["grounded"]["method"],REVIEWED_QUESTION_SELECTOR)
        self.assertEqual(ask(out,cid,second,local_retrieval=True)["answer"],a["content"]["text"])
        self.assertIsNone(ask(out,cid,"Hvor mange parker finnes i hele landet?",local_retrieval=True)["answer"])
        rows,mode=load_index(out,cid,local_retrieval=True)
        bad=copy.deepcopy(result);bad["answer"]="Analysen gjelder to parker i den valgte bydelen."
        with self.assertRaises(ValueError):audit(bad,rows,first,cid,mode)
        for mutation in (
            lambda n:n.update(reviewed_direct_questions=[]),
            lambda n:n.update(reviewed_direct_questions=[first,first]),
            lambda n:n.update(reviewed_direct_questions=["Hva undersøkte den andre studien?"]),
            lambda n:n.pop("reviewed_limit"),
            lambda n:n.update(reviewed_limit="kan ikke brukes som bevis for alle bydeler."),
            lambda n:n.update(reviewed_paragraph=False),
        ):
            x=copy.deepcopy(a);mutation(x["origin"]["local_editorial_summary"])
            with self.assertRaises(ValueError):normalize(x,local_retrieval=True)
        row=copy.deepcopy(rows[0]);other=copy.deepcopy(row["evidence"][0])
        other["origin"]["local_editorial_summary"].pop("reviewed_direct_questions")
        row["evidence"].append(other)
        self.assertEqual(extract_answer(row,first)["status"],"unsupported")
        row["evidence"][-1]["origin"]["local_editorial_summary"].update(reviewed_direct_questions=[first],
            reviewed_limit="Den fastslår bare registrerte besøk i april. "+limit)
        self.assertEqual(extract_answer(row,first)["status"],"unsupported")
        with self.assertRaises(ValueError):normalize(a)
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse()
                return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,first_result=post(first);self.assertEqual(st,200);self.assertEqual(first_result["answer"],prefix)
            st,lim=post("Hva kan kilden ikke fastslå?",first_result["dialogue"]);self.assertEqual(st,200)
            self.assertEqual(lim["answer"],limit);self.assertEqual(lim["evidence"],first_result["evidence"])
            st,replay=post("Vis kildene",lim["dialogue"]);self.assertEqual(st,200)
            self.assertEqual(replay["evidence"],first_result["evidence"])
        finally:server.shutdown();server.server_close();thread.join()

    def test_claim_bound_editorial_case_is_not_a_concept(self):
        from role_find import reviewed_concept_definition, reviewed_local_paragraph
        row=fixture("document","Fiktiv verkstedlogg","Hva dokumenterer den fiktive verkstedloggen?")
        claim=row["canonical_fact_ids"][0]
        row["origin"].update(record_key="logg:document",trace_type="claim_supported",claim_ids=[claim])
        limit="Loggen fastslår ikke hva som skjedde neste dag."
        row["content"]["text"]="Loggen beskriver en levering i verkstedet. "+limit
        note=row["origin"]["local_editorial_summary"]
        note.update(reviewed_paragraph=True,reviewed_limit=limit)
        normalized=normalize(row,local_retrieval=True)
        q=note["reviewed_questions"][0]
        self.assertFalse(reviewed_concept_definition(normalized))
        self.assertTrue(reviewed_local_paragraph(normalized))
        self.assertTrue(reviewed_question_match(normalized,q))
        for label, mutate in (
            ("empty claims",lambda r:r["evidence"][0]["origin"].update(claim_ids=[])),
            ("wrong claim",lambda r:r["evidence"][0]["origin"].update(claim_ids=["synthetic:other"])),
            ("unreviewed",lambda r:r["evidence"][0]["origin"]["local_editorial_summary"].update(reviewed_paragraph=False)),
            ("wrong anchor",lambda r:r["evidence"][0]["origin"]["local_editorial_summary"].update(source_claim_reference="synthetic:other")),
            ("missing locator",lambda r:r["evidence"][0]["origin"]["local_editorial_summary"].update(source_locator="")),
            ("nonlocal",lambda r:r.update(use_scope="production")),
            ("training",lambda r:r["authorization"].update(training_approved=True)),
            ("mixed provenance",lambda r:r["evidence"].append(normalize(fixture(),local_retrieval=True)["evidence"][0])),
        ):
            with self.subTest(label=label):
                altered=copy.deepcopy(normalized);mutate(altered)
                self.assertFalse(reviewed_question_match(altered,q))
                self.assertFalse(reviewed_local_paragraph(altered))
        out,cid=self.corpus([row])
        direct=ask(out,cid,q,local_retrieval=True)
        self.assertEqual(direct["answer"],row["content"]["text"])
        self.assertEqual(direct["grounded"]["method"],REVIEWED_QUESTION_SELECTOR)
        self.assertTrue(direct["answer_audit"]["extraction_replayed"])
        self.assertIsNone(ask(out,cid,"Hvorfor kom leveringen neste dag?",local_retrieval=True)["answer"])
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(question,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":question,"dialogue":ctx or {}}),
                    headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();self.assertEqual(r.status,200);return json.loads(r.read())
            finally:conn.close()
        try:
            first=post(q)
            self.assertEqual(first["answer"],row["content"]["text"])
            self.assertEqual(post("Vis kildene",first["dialogue"])["evidence"],first["evidence"])
            self.assertEqual(post("Hva kan kilden ikke fastslå?",first["dialogue"])["answer"],limit)
            bad=copy.deepcopy(first["dialogue"]);bad["grounded_context"]["evidence_sha256"]="0"*64
            self.assertFalse(post("Hva kan kilden ikke fastslå?",bad)["evidence"])
        finally:server.shutdown();server.server_close();thread.join()
        other=copy.deepcopy(row);other["id"]="synthetic:second-document";other["title"]="Annen fiktiv verkstedlogg"
        other["content"]["text"]="Loggen beskriver en forsinkelse i verkstedet. "+limit
        other["origin"]["record_key"]="logg:second-document"
        out,cid=self.corpus([row,other],"ambiguous-document")
        self.assertEqual(ask(out,cid,q,local_retrieval=True)["status"],"ambiguous")

    def test_reviewed_cross_fact_followup_and_replay(self):
        q1="Når åpnet det fiktive arkivet?"
        q2="Hvor ligger det fiktive arkivet?"
        q3="Hvem eier det fiktive arkivet?"
        follow="Og hvor ligger det?"
        a=fixture("opening","Fiktivt arkiv – åpning",q1)
        b=fixture("location","Fiktivt arkiv – sted",q2)
        c=fixture("ownership","Fiktivt arkiv – eier",q3)
        texts=["Arkivet åpnet i et illustrativt år. Dette er en fiktiv test.",
               "Arkivet ligger i en oppdiktet gate. Dette er en fiktiv test.",
               "Arkivet eies av en tenkt forening. Dette er en fiktiv test."]
        for row,text in zip((a,b,c),texts):
            claim=row["canonical_fact_ids"][0]
            row["origin"].update(record_key="local:"+row["id"],trace_type="claim_supported",claim_ids=[claim])
            row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
            row["content"]["text"]=text
        na=a["origin"]["local_editorial_summary"];nb=b["origin"]["local_editorial_summary"]
        na["reviewed_followups"]=[dict(question=follow,expanded_question=q2,target_fact_id=b["canonical_fact_ids"][0])]
        nb["reviewed_followups"]=[dict(question="Og hvem eier det?",expanded_question=q3,target_fact_id=c["canonical_fact_ids"][0])]
        def run(rows,name,scenario):
            out,cid=self.corpus(rows,name)
            server=make_server(out,cid,port=0,local_retrieval=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def post(q,ctx=None):
                conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                try:
                    conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                    r=conn.getresponse();self.assertEqual(r.status,200);return json.loads(r.read())
                finally:conn.close()
            try:scenario(post)
            finally:server.shutdown();server.server_close();thread.join()
        def happy(post):
            first=post(q1);self.assertEqual(first["status"],"grounded_answer")
            second=post(follow,first["dialogue"])
            self.assertEqual(second["answer"],texts[1])
            self.assertEqual(second["evidence"][0]["record_id"],b["id"])
            self.assertEqual(second["contextual_question"]["resolved"],q2)
            third=post("Og hvem eier det?",second["dialogue"])
            self.assertEqual(third["answer"],texts[2])
            self.assertEqual(post("Vis kildene",third["dialogue"])["evidence"],third["evidence"])
            self.assertNotEqual(post(follow)["status"],"grounded_answer")
            self.assertNotEqual(post("Og hvor ligger det i 2025?",first["dialogue"])["status"],"grounded_answer")
            forged=copy.deepcopy(first["dialogue"]);forged["grounded_context"]["evidence_sha256"]="0"*64
            self.assertNotEqual(post(follow,forged)["status"],"grounded_answer")
        run([a,b,c],"cross-fact",happy)
        def denied(post):
            first=post(q1);self.assertEqual(first["status"],"grounded_answer")
            second=post(follow,first["dialogue"])
            self.assertNotEqual(second["status"],"grounded_answer")
            self.assertNotIn("contextual_question",second)
        wrong=copy.deepcopy(a);wrong["origin"]["local_editorial_summary"]["reviewed_followups"][0]["target_fact_id"]="synthetic:wrong"
        run([wrong,b,c],"cross-wrong",denied)
        duplicate=copy.deepcopy(b);duplicate["id"]="synthetic:duplicate";duplicate["title"]="Et annet fiktivt arkiv"
        duplicate["content"]["text"]="Et annet arkiv ligger i en annen gate. Dette er en fiktiv test."
        run([a,b,c,duplicate],"cross-ambiguous",denied)
        run([a,c],"cross-absent",denied)
        for mutated in ([],[{"question":follow,"expanded_question":q2,"target_fact_id":"x?"}],
                        [{"question":follow,"expanded_question":follow,"target_fact_id":"synthetic:location"}],
                        [{"question":follow,"expanded_question":q2,"target_fact_id":a["canonical_fact_ids"][0]}]):
            invalid=copy.deepcopy(a);invalid["origin"]["local_editorial_summary"]["reviewed_followups"]=mutated
            with self.assertRaises(ValueError):normalize(invalid,local_retrieval=True)
        with self.assertRaises(ValueError):normalize(a)

    def test_alias_collision_fails_closed(self):
        out,cid=self.corpus([fixture(),fixture("two","En annen fiktiv studie")])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["status"],"ambiguous")
        self.assertIsNone(r["answer"])
    def test_title_collision_fails_closed(self):
        q="Hva er Fiktiv byplanstudie?"
        out,cid=self.corpus([fixture("one","Fiktiv studie av areal",q),fixture("two",TITLE,"Hva er den andre fiktive studien?")])
        r=ask(out,cid,q,local_retrieval=True)
        self.assertEqual(r["status"],"ambiguous")
        self.assertIsNone(r["answer"])
    def test_reject_malformed_and_nonlocal(self):
        row=fixture()
        with self.assertRaises(ValueError):normalize(row)
        for bad in [[],[QUESTION,QUESTION.upper()],["<script>?"],["No question mark"],[QUESTION+"?"]]:
            x=copy.deepcopy(row);x["origin"]["local_editorial_summary"]["reviewed_questions"]=bad
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                normalize(x,local_retrieval=True)
        x=copy.deepcopy(row);x["authorization"]["training_approved"]=True
        with self.assertRaises(ValueError):normalize(x,local_retrieval=True)
    def test_every_citation_requires_same_explicit_question(self):
        row=normalize(fixture(),local_retrieval=True)
        self.assertTrue(reviewed_question_match(row,QUESTION))
        other=copy.deepcopy(row["evidence"][0])
        other["origin"]["local_editorial_summary"].pop("reviewed_questions")
        row["evidence"].append(other)
        self.assertFalse(reviewed_question_match(row,QUESTION))
        row["evidence"].pop()
        row["authorization"]["factual_reviewed"]=1
        self.assertFalse(reviewed_question_match(row,QUESTION))
    def test_complete_reviewed_paragraph_preserves_qualifiers(self):
        row=fixture()
        text=("Den fiktive studien undersøker lokale parker. "
              "Materialet gir en beskrivelse av ett sted. "
              "Det beviser ikke at alle byer er like.")
        row["content"]["text"]=text
        row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        out,cid=self.corpus([row])
        r=ask(out,cid,QUESTION,local_retrieval=True)
        self.assertEqual(r["answer"],text)
        self.assertEqual(r["evidence"][0]["quote"],text)
        x=copy.deepcopy(row);x["origin"]["local_editorial_summary"].pop("reviewed_paragraph")
        out,cid=self.corpus([x],"unapproved-paragraph")
        self.assertEqual(ask(out,cid,QUESTION,local_retrieval=True)["status"],"needs_review")
        for invalid in ["For kort.", "Første setning. <script>Andre setning.", "Første setning. Andre setning. Tredje setning. Fjerde setning. Femte setning."]:
            x=copy.deepcopy(row);x["content"]["text"]=invalid
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                normalize(x,local_retrieval=True)

    def test_explicit_polarity_requires_literal_source_and_scope(self):
        from role_evidence import polarity_answer,polarity_question
        cases=[
            ("Mina har et kart. Nora har ikke et kart.","Har Mina et kart ifølge kilden?","Ja.","Mina har et kart."),
            ("Mina har et kart. Nora har ikke et kart.","Har Nora et kart ifølge kilden?","Nei.","Nora har ikke et kart."),
            ("Mina har med seg et kart. Nora har et kompass.","Har Mina med seg et kart ifølge teksten?","Ja.","Mina har med seg et kart."),
            ("Mina har ikke et kart med seg. Nora har et kart.","Har Mina et kart med seg ifølge notatet?","Nei.","Mina har ikke et kart med seg."),
            ("Det er uavklart om Mina har et kart. Nora har et kart.","Har Mina et kart ifølge kilden?","Uavklart.","Det er uavklart om Mina har et kart."),
            ("Prøven er varm. Døren er ikke åpen.","Er prøven varm ifølge teksten?","Ja.","Prøven er varm."),
            ("Prøven er varm. Døren er ikke åpen.","Er døren åpen ifølge teksten?","Nei.","Døren er ikke åpen."),
            ("Om prøven er varm, er uavklart. Døren er åpen.","Er prøven varm ifølge loggen?","Uavklart.","Om prøven er varm, er uavklart."),
            ("Notatet bekrefter at Mina har et kart. Nora har et kompass.","Ifølge notatet, har Mina et kart?","Ja.","Notatet bekrefter at Mina har et kart."),
            ("Loggen avgjør ikke om Mina har et kart. Nora har et kart.","Har Mina et kart ifølge loggen?","Uavklart.","Loggen avgjør ikke om Mina har et kart.")]
        for scene,q,a,quote in cases:
            with self.subTest(q=q,scene=scene):
                actual=polarity_answer(scene,q)
                self.assertEqual(actual,{"status":"answered","answer":a,"quote":quote})
        bad=[
            ("Nora har et kart.","Har Mina et kart ifølge teksten?"),
            ("Mina har et kompass.","Har Mina et kart ifølge teksten?"),
            ("Mina har et kart. Mina har ikke et kart.","Har Mina et kart ifølge teksten?"),
            ("Mina har et kart. Mina har et kart.","Har Mina et kart ifølge teksten?"),
            ("Mina Olsen har et kart.","Har Mina et kart ifølge teksten?"),
            ("Mina har ikke bare et kart.","Har Mina et kart ifølge teksten?"),
            ("Mina har kanskje et kart.","Har Mina et kart ifølge teksten?"),
            ("Mina hadde et kart i går.","Har Mina et kart ifølge teksten?"),
            ("Mina har et kart. Det var bare en hypotese.","Har Mina et kart ifølge teksten?"),
            ("Mina har et kart.","Har Mina et kart?"),
            ("Mina har et kart.","Har Mina ikke et kart ifølge teksten?"),
            ("Mina har et kart.","Har Mina et kart akkurat nå ifølge teksten?"),
            ("Mina har et kart.","Har Mina et kart og et kompass ifølge teksten?"),
            ("Prøven er varm dersom lyset er på.","Er prøven varm ifølge teksten?"),
            ("Prøven er kanskje varm.","Er prøven varm ifølge teksten?"),
            ("Prøven er varm i dag.","Er prøven varm ifølge teksten?"),
            ("Prøven er varm. Døren er varm. Lampen er varm.","Er prøven varm ifølge teksten?"),
            ("Det er uavklart om prøven er varm. Prøven er varm.","Er prøven varm ifølge teksten?"),
            ("Mina har lukket døren.","Har Mina lukket døren ifølge teksten?"),
            ("Mina har et kart.","Har hun et kart ifølge teksten?")]
        for scene,q in bad:
            with self.subTest(q=q,scene=scene):
                self.assertNotIn("answer",polarity_answer(scene,q))
        self.assertIsNone(polarity_question("Er Mina i lesesalen ifølge kilden?"))

    def test_polarity_http_source_binding_unknown_conflict_and_replay(self):
        from role_find import POLARITY_SELECTOR
        a=fixture("state1","Fiktiv pakkeliste","Hva noterte den fiktive pakkelisten?")
        a["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        a["content"]["text"]="Mina har et kart. Nora har ikke et kart."
        e=fixture("state2","Fiktivt prøvenotat","Hva viser det fiktive prøvenotatet?")
        e["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        e["content"]["text"]="Prøven er varm. Det er ukjent om lampen er tent."
        out,cid=self.corpus([a,e])
        for q,answer,quote in [("Har Mina et kart ifølge kilden?","Ja.","Mina har et kart."),("Har Nora et kart ifølge kilden?","Nei.","Nora har ikke et kart."),("Er lampen tent ifølge teksten?","Uavklart.","Det er ukjent om lampen er tent.")]:
            r=ask(out,cid,q,local_retrieval=True)
            self.assertEqual(r["status"],"grounded_answer")
            self.assertEqual(r["grounded"]["method"],POLARITY_SELECTOR)
            self.assertEqual(r["answer"],answer)
            self.assertEqual(r["evidence"][0]["quote"],quote)
            self.assertTrue(r["answer_audit"]["extraction_replayed"])
            self.assertFalse(r["answer_audit"]["factual_truth_verified"])
        b=fixture("state3","Fiktiv reiseliste","Hva noterte den andre pakkelisten?")
        b["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        b["content"]["text"]="Mina har ikke et kart. Kari har et kart."
        root,cid2=self.corpus([a,b],"conflict")
        q="Har Mina et kart ifølge kilden?"
        opposed=ask(root,cid2,q,local_retrieval=True)
        self.assertEqual(opposed["status"],"grounded_conflict")
        self.assertIsNone(opposed["answer"])
        self.assertEqual(opposed["source_polarities"],[{"record_id":a["id"],"answer":"Ja."},{"record_id":b["id"],"answer":"Nei."}])
        self.assertEqual(opposed["answer_audit"]["kind"],"source_conflict")
        self.assertFalse(opposed["answer_audit"]["factual_truth_verified"])
        from aha_assistant import load_index
        from answer_audit import audit
        rows,mode=load_index(root,cid2,local_retrieval=True)
        tampered=copy.deepcopy(opposed);tampered["source_polarities"][0]["answer"]="Nei."
        with self.assertRaises(ValueError):audit(tampered,rows,q,cid2,mode)
        self.assertEqual(ask(root,cid2,q,topic=a["title"],local_retrieval=True)["answer"],"Ja.")
        d=fixture("third","Fiktiv tredje oversikt","Hva undersøkte den tredje studien?")
        d["content"]["text"]="Det er ukjent om Mina har et kart. Jon har et kart."
        d["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        third,cid3=self.corpus([a,b,d],"three")
        self.assertEqual(ask(third,cid3,q,local_retrieval=True)["status"],"ambiguous")
        # Nonidentical title which contains all scope words remains ambiguous
        # instead of hiding a competing source.
        overlapping=copy.deepcopy(b);overlapping["title"]="Fiktiv annen pakkeliste"
        overlap,cid4=self.corpus([a,overlapping],"overlap")
        self.assertEqual(ask(overlap,cid4,q,topic=a["title"],local_retrieval=True)["status"],"grounded_conflict")
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None,topic=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                body={"question":q,"dialogue":ctx or {}}
                if topic:body["topic"]=topic
                conn.request("POST","/api/ask",json.dumps(body),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            for q,expected in [("Har Mina et kart ifølge kilden?","Ja."),("Har Nora et kart ifølge kilden?","Nei."),("Er lampen tent ifølge teksten?","Uavklart.")]:
                st,r=post(q);self.assertEqual(st,200);self.assertEqual(r["answer"],expected)
                self.assertTrue(r["dialogue"])
                st,b=post("Vis kilden",r["dialogue"]);self.assertEqual(st,200);self.assertEqual(r["evidence"],b["evidence"])
                forged=copy.deepcopy(r["dialogue"]);forged["grounded_context"]["evidence_sha256"]="1"*64
                st,b=post("Vis kilden",forged);self.assertEqual(st,200);self.assertFalse(b["evidence"])
            for q in ["Har Mina et kart?","Har Mina en nøkkel ifølge kilden?","Har Mina et kart akkurat nå?","Er lampen ikke tent ifølge kilden?"]:
                st,r=post(q);self.assertEqual(st,200);self.assertIsNone(r["answer"])
            st,b=post("Har Mina et kart ifølge kilden?",topic=e["title"]);self.assertEqual(st,200);self.assertIsNone(b["answer"])
        finally:server.shutdown();server.server_close();thread.join()

    def test_opposed_polarity_http_replays_same_two_sources_and_abstains(self):
        a=fixture("positive","Fiktiv grønn logg","Hva viser grønn logg?")
        b=fixture("negative","Fiktiv rød logg","Hva viser rød logg?")
        for row,text in [(a,"Linn har en nøkkel. Ole har en nøkkel."),(b,"Linn har ikke en nøkkel. Jon har en nøkkel.")]:
            row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True;row["content"]["text"]=text
        root,cid=self.corpus([a,b]);server=make_server(root,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None,topic=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                payload={"question":q,"dialogue":ctx or {}}
                if topic:payload["topic"]=topic
                c.request("POST","/api/ask",json.dumps(payload),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=c.getresponse();return r.status,json.loads(r.read())
            finally:c.close()
        try:
            st,r=post("Har Linn en nøkkel ifølge kilden?");self.assertEqual(st,200);self.assertEqual(r["status"],"grounded_conflict")
            self.assertIsNone(r["answer"]);self.assertIn("comparison_context",r["dialogue"])
            for q in ("Vis kildene","Hva skiller dem?","Hvorfor?"):
                st,b=post(q,r["dialogue"]);self.assertEqual(st,200)
                self.assertIsNone(b["answer"]);self.assertEqual(b["source_polarities"],r["source_polarities"])
                self.assertEqual(b["evidence"],r["evidence"]);self.assertEqual(b["dialogue"],r["dialogue"])
                self.assertFalse(b["answer_audit"]["factual_truth_verified"])
            for mutation in ("question","digest","order"):
                forged=copy.deepcopy(r["dialogue"]);state=forged["comparison_context"]
                if mutation=="question":state["question"]="Har Ole en nøkkel ifølge kilden?"
                elif mutation=="digest":state["evidence_sha256"][0]="0"*64
                else:state["evidence_sha256"].reverse()
                st,b=post("Vis kildene",forged);self.assertEqual(st,200);self.assertFalse(b["evidence"]);self.assertNotIn("source_polarities",b)
        finally:server.shutdown();server.server_close();thread.join()

    def test_reviewed_limit_exact_suffix_and_source_replay(self):
        from role_find import LIMIT_SELECTOR, reviewed_limit_answer
        from answer_audit import audit
        from aha_assistant import load_index
        a=fixture("limits","Fiktiv parkstudie","Hva undersøkte den fiktive parkstudien?")
        note=a["origin"]["local_editorial_summary"]
        a["content"]["text"]="Studien beskriver en park. Materialet dekker bare ett sted. Det beviser ikke at alle parker er like."
        note.update(reviewed_paragraph=True,reviewed_limit="Materialet dekker bare ett sted. Det beviser ikke at alle parker er like.")
        out,cid=self.corpus([a]);rows,mode=load_index(out,cid,local_retrieval=True)
        q=f'Hva er begrensningen ved «{a["title"]}»?'
        result=ask(out,cid,q,local_retrieval=True)
        self.assertEqual(result["status"],"grounded_answer")
        self.assertEqual(result["grounded"]["method"],LIMIT_SELECTOR)
        self.assertEqual(result["answer"],note["reviewed_limit"])
        self.assertEqual(result["evidence"][0]["quote"],a["content"]["text"])
        self.assertTrue(result["answer_audit"]["extraction_replayed"])
        self.assertFalse(result["answer_audit"]["factual_truth_verified"])
        changed=copy.deepcopy(result);changed["answer"]="Alle parker er like."
        with self.assertRaises(ValueError):audit(changed,rows,q,cid,mode)
        for fragment in ["Det beviser at alle parker er like.","Studien beskriver en park.","beviser ikke at alle parker er like.",""]:
            bad=copy.deepcopy(a);bad["origin"]["local_editorial_summary"]["reviewed_limit"]=fragment
            with self.subTest(fragment=fragment),self.assertRaises(ValueError):
                normalize(bad,local_retrieval=True)
        row=copy.deepcopy(rows[0]);other=copy.deepcopy(row["evidence"][0])
        other["origin"]["local_editorial_summary"].pop("reviewed_limit")
        row["evidence"].append(other)
        self.assertEqual(reviewed_limit_answer(row,a["title"].casefold())["status"],"unsupported")
        row["evidence"][-1]["origin"]["local_editorial_summary"]["reviewed_limit"]="Det beviser ikke at alle parker er like."
        self.assertEqual(reviewed_limit_answer(row,a["title"].casefold())["status"],"unsupported")
        b=fixture("other",a["title"],"Hva undersøkte den andre studien?")
        out,cid=self.corpus([a,b],"collision")
        self.assertIsNone(ask(out,cid,q,local_retrieval=True)["answer"])
        x=copy.deepcopy(a);x["origin"]["local_editorial_summary"].pop("reviewed_paragraph")
        with self.assertRaises(ValueError):normalize(x,local_retrieval=True)
        with self.assertRaises(ValueError):normalize(a)

    def test_http_reviewed_limit_followup_preserves_source_and_rejects_forgery(self):
        a=fixture("one","Fiktiv parkstudie","Hva undersøkte den første parkstudien?")
        a["content"]["text"]="Studien beskriver en park. Materialet dekker bare ett sted. Det beviser ikke at alle parker er like."
        a["origin"]["local_editorial_summary"].update(reviewed_paragraph=True,reviewed_limit="Det beviser ikke at alle parker er like.")
        b=fixture("other","Fiktiv studie av torg","Hva undersøkte den andre studien?")
        b["content"]["text"]="Studien beskriver torg. Det er et avgrenset materiale."
        b["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        out,cid=self.corpus([a,b]);server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None,topic=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                payload={"question":q,"dialogue":ctx or {}}
                if topic:payload["topic"]=topic
                conn.request("POST","/api/ask",json.dumps(payload),headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,first=post("Forklar "+a["title"]);self.assertEqual(st,200)
            for q in ["Hva er begrensningen?","Hva beviser dette ikke?","Hva kan vi ikke slutte av det?"]:
                st,r=post(q,first["dialogue"]);self.assertEqual(st,200)
                self.assertEqual(r["answer"],a["origin"]["local_editorial_summary"]["reviewed_limit"])
                self.assertEqual(r["evidence"],first["evidence"])
                self.assertEqual(r["dialogue"],first["dialogue"])
                st,replay=post("Vis kilden",r["dialogue"]);self.assertEqual(st,200)
                self.assertEqual(replay["evidence"],first["evidence"])
            for field,value in [("record_id",b["id"]),("question","Forklar "+b["title"]),("evidence_sha256","0"*64)]:
                forged=copy.deepcopy(first["dialogue"]);forged["grounded_context"][field]=value
                st,r=post("Hva er begrensningen?",forged);self.assertEqual(st,200)
                self.assertIsNone(r["answer"]);self.assertFalse(r["evidence"])
            st,other=post("Forklar "+b["title"])
            st,missing=post("Hva er begrensningen?",other["dialogue"])
            self.assertIsNone(missing["answer"]);self.assertEqual(missing["evidence"],other["evidence"])
            st,scope=post("Hva er begrensningen?",first["dialogue"],b["title"])
            self.assertIsNone(scope["answer"]);self.assertFalse(scope["evidence"])
            st,empty=post("Hva er begrensningen?")
            self.assertIsNone(empty["answer"]);self.assertFalse(empty["evidence"])
            st,direct=post('Hva er begrensningen ved «'+a["title"]+'»?')
            self.assertEqual(direct["answer"],a["origin"]["local_editorial_summary"]["reviewed_limit"])
            st,replay=post("Vis kilden",direct["dialogue"]);self.assertEqual(replay["evidence"],direct["evidence"])
            st,unrelated=post("Hva er begrensningen ved «Ukjent studie»?",first["dialogue"])
            self.assertIsNone(unrelated["answer"]);self.assertEqual(unrelated["dialogue"],{})
            st,comp=post('Sammenlign «'+a["title"]+'» og «'+b["title"]+'»')
            self.assertEqual(comp["status"],"grounded_comparison")
            st,ambiguous=post("Hva er begrensningen?",comp["dialogue"])
            self.assertIsNone(ambiguous["answer"])
        finally:server.shutdown();server.server_close();thread.join()

    def test_pair_limits_require_both_exact_reviewed_sources(self):
        from academy_dialogue import _pair_limits
        def hit(key, title, text, limit):
            return dict(record_id=key,title=title,quote=text,citations=[dict(origin=dict(
                local_editorial_summary=dict(reviewed_paragraph=True,reviewed_limit=limit)))])
        a=hit("a","Park","Parken er undersøkt i april. Det fastslår ikke forholdene i juli.","Det fastslår ikke forholdene i juli.")
        b=hit("b","Torg","Torget er undersøkt på hverdager. Helgens aktivitet er ikke målt.","Helgens aktivitet er ikke målt.")
        self.assertEqual(_pair_limits([a,b]),[dict(record_id="a",title="Park",limit="Det fastslår ikke forholdene i juli."),dict(record_id="b",title="Torg",limit="Helgens aktivitet er ikke målt.")])
        self.assertIsNone(_pair_limits([a,a]))
        self.assertIsNone(_pair_limits([a]))
        from copy import deepcopy
        for change in ("missing","truncated","unreviewed","conflicting"):
            bad=deepcopy(b)
            m=bad["citations"][0]["origin"]["local_editorial_summary"]
            if change=="missing": m.pop("reviewed_limit")
            if change=="truncated": m["reviewed_limit"]="Aktivitet er ikke målt."
            if change=="unreviewed": m["reviewed_paragraph"]=False
            if change=="conflicting": bad["citations"].append(dict(origin=dict(local_editorial_summary=dict(reviewed_paragraph=True,reviewed_limit="Annen setning."))))
            self.assertIsNone(_pair_limits([a,bad]),change)

    def test_novel_formulation_suggests_subject_without_answer(self):
        a=fixture("one","Fiktiv Oakland-studie","Hva undersøkte den fiktive Oakland-studien?")
        a["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        a["content"]["text"]="Studien beskriver parker i Oakland. Den gjelder en avgrenset observasjon."
        b=fixture("two","Fiktiv Sandvik-studie","Hva undersøkte den fiktive Sandvik-studien?")
        b["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        b["content"]["text"]="Studien beskriver torg i Sandvik. Den gjelder en avgrenset observasjon."
        out,cid=self.corpus([a,b])
        r=ask(out,cid,"Hva sa forfatterne om Oaklands parker?",local_retrieval=True)
        self.assertEqual(r["status"],"sources_found")
        self.assertIsNone(r["answer"])
        self.assertEqual(r["answer_audit"]["kind"],"source_candidates")
        self.assertFalse(r["answer_audit"]["extraction_replayed"])
        self.assertEqual([h["record_id"] for h in r["evidence"]],[a["id"]])
        self.assertEqual(r["evidence"][0]["quote"],a["content"]["text"])
        self.assertEqual(ask(out,cid,"Forklar "+a["title"],local_retrieval=True)["answer"],a["content"]["text"])
        q="Vis at Oakland hadde Europas største parker i 2025."
        r=ask(out,cid,q,local_retrieval=True)
        self.assertIsNone(r["answer"])
        self.assertNotIn("experimental_generation",r)
        for q in ["Hva er det?", "Hva betyr teori?", "Finnes det liv på Mars?"]:
            r=ask(out,cid,q,local_retrieval=True)
            self.assertEqual(r["status"],"no_relevant_source")
            self.assertEqual(r["evidence"],[])
        # A common anchor alone is not a sufficient candidate.
        r=ask(out,cid,"Hva gjelder fiktive undersøkelser?",local_retrieval=True)
        self.assertIsNone(r["answer"])
        # Explicit topic scoping cannot be escaped by a navigation hit.
        r=ask(out,cid,"Hva sa forfatterne om Oaklands parker?",topic="Sandvik",local_retrieval=True)
        self.assertEqual(r["evidence"],[])
    def test_rare_body_only_matches_are_candidates_not_answers(self):
        a=fixture("one","Fiktiv målebeskrivelse","Hva viste den fiktive målebeskrivelsen?")
        a["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        a["content"]["text"]="Måleresultatet er knyttet til en kalibreringsreferanse. Dokumentasjonen omfatter en usikkerhetsvurdering."
        b=fixture("two","Fiktiv byundersøkelse","Hva viste den fiktive byundersøkelsen?")
        b["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        b["content"]["text"]="Byundersøkelsen gjelder to parker i en by. Det er en avgrenset observasjon."
        root,cid=self.corpus([a,b])
        q="Hvorfor knyttes måleresultatet til en kalibreringsreferanse?"
        r=ask(root,cid,q,local_retrieval=True)
        self.assertEqual(r["status"],"sources_found")
        self.assertIsNone(r["answer"])
        self.assertEqual([h["record_id"] for h in r["evidence"]],[a["id"]])
        self.assertFalse(r["answer_audit"]["extraction_replayed"])
        # A single rare body term is not enough, even if it resembles a title.
        q="Hva med kalibreringsreferanse?"
        self.assertEqual(ask(root,cid,q,local_retrieval=True)["evidence"],[])
        self.assertEqual(ask(root,cid,"Hvorfor knyttes måleresultatet til en kalibreringsreferanse?",topic="byundersøkelse",local_retrieval=True)["evidence"],[])

    def test_descriptive_comparison_can_suggest_one_passage_without_a_relation(self):
        row=fixture("one","Fiktive metoder for dyrking","Hva beskriver dyrkingsstudien?")
        row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        row["content"]["text"]="Forskeren måler spiringen og teller røttene. De to målingene beskriver forskjellige egenskaper."
        other=fixture("two","Fiktiv studie av belysning","Hva beskriver lysstudien?")
        other["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        other["content"]["text"]="Forskeren måler lyset. Resultatet gjelder lysforhold i drivhuset."
        out,cid=self.corpus([row,other])
        q="Hva er forskjellen på å måle spiringen og å telle røttene?"
        r=ask(out,cid,q,local_retrieval=True)
        self.assertEqual(r["status"],"sources_found")
        self.assertIsNone(r["answer"])
        self.assertEqual([h["title"] for h in r["evidence"]],[row["title"]])
        self.assertEqual(r["answer_audit"]["kind"],"source_candidates")
        for q in ['Sammenlign «å måle spiringen» og «å telle røttene»',
                  "Hva er forskjellen på spiringen og teleskopet?"]:
            r=ask(out,cid,q,local_retrieval=True)
            self.assertIsNone(r["answer"]);self.assertEqual(r["evidence"],[])

    def test_explicit_named_location_binding_and_full_source_audit(self):
        a=fixture("loc1","Fiktiv første romlogg","Hva undersøkte den første fiktive romloggen?")
        a["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        a["content"]["text"]="Mina er i lesesalen. Nora er i verkstedet."
        b=fixture("loc2","Fiktiv annen romlogg","Hva undersøkte den andre fiktive romloggen?")
        b["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        b["content"]["text"]="Mina er i arkivet. Nora er i galleriet."
        q="Hvor er Mina ifølge kilden?"
        out,cid=self.corpus([a])
        r=ask(out,cid,q,local_retrieval=True)
        self.assertEqual(r["status"],"grounded_answer")
        self.assertEqual(r["answer"],"I lesesalen.")
        self.assertEqual(r["evidence"][0]["quote"],"Mina er i lesesalen.")
        self.assertEqual(r["grounded"]["method"],"explicit-source-location-binding-v1")
        self.assertTrue(r["answer_audit"]["extraction_replayed"])
        self.assertIn("ikke en bekreftet nåværende posisjon",r["message"])
        for phrase in ["Hvor er Mina akkurat nå?","Hvor er Mina?","Hvor bor Mina?",
                       "Hvor er Min ifølge kilden?","Hvilket rom er Mina i ifølge loggen?"]:
            self.assertIsNone(ask(out,cid,phrase,local_retrieval=True)["answer"])
        out2,cid2=self.corpus([a,b],"location-ambiguous")
        self.assertEqual(ask(out2,cid2,q,local_retrieval=True)["status"],"ambiguous")
        self.assertEqual(ask(out2,cid2,q,topic=a["title"],local_retrieval=True)["answer"],"I lesesalen.")
        b["content"]["text"]="Mina kan være i arkivet. Nora er i galleriet."
        out3,cid3=self.corpus([a,b],"location-needs-review")
        self.assertEqual(ask(out3,cid3,q,local_retrieval=True)["status"],"needs_review")

    def test_location_dialogue_replays_exact_source_not_a_live_position(self):
        row=fixture("loc1","Fiktiv romlogg","Hva undersøkte den fiktive romloggen?")
        row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        row["content"]["text"]="Mina er i lesesalen. Nora er i verkstedet."
        out,cid=self.corpus([row]);srv=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            c=http.client.HTTPConnection("127.0.0.1",srv.server_port,timeout=5)
            try:
                c.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),
                          headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=c.getresponse();return r.status,json.loads(r.read())
            finally:c.close()
        try:
            st,r=post("Hvor er Mina ifølge kilden?");self.assertEqual(st,200)
            self.assertEqual(r["answer"],"I lesesalen.");self.assertTrue(r["dialogue"]["grounded_context"])
            st,b=post("Vis kilden",r["dialogue"]);self.assertEqual(st,200)
            self.assertEqual(b["evidence"],r["evidence"]);self.assertIsNone(b["answer"])
            forged=copy.deepcopy(r["dialogue"]);forged["grounded_context"]["question"]="Hvor er Nora ifølge kilden?"
            st,b=post("Vis kilden",forged);self.assertEqual(st,200);self.assertFalse(b["evidence"])
            st,b=post("Hvor er Mina akkurat nå?",r["dialogue"]);self.assertEqual(st,200);self.assertIsNone(b["answer"])
            st,b=post("Hvor er Nora ifølge kilden?",r["dialogue"]);self.assertEqual(st,200);self.assertEqual(b["answer"],"I verkstedet.")
        finally:srv.shutdown();srv.server_close();thread.join()

    def test_novel_navigation_requires_explicit_choice_before_grounded_dialogue(self):
        a=fixture("one","Fiktiv Oakland-studie","Hva undersøkte den fiktive Oakland-studien?")
        a["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
        a["content"]["text"]="Studien beskriver parker i Oakland. Den gjelder en avgrenset observasjon."
        out,cid=self.corpus([a])
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {} }),
                             headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,r=post("Hva sa forfatterne om Oaklands parker?")
            self.assertEqual(st,200);self.assertEqual(r["status"],"sources_found")
            self.assertNotIn("grounded_context",r["dialogue"])
            candidate=r["dialogue"]
            self.assertIn("candidate_context",candidate)
            for q in ("Vis kilden","Hvorfor?","Ja"):
                st,b=post(q,candidate)
                self.assertEqual(st,200);self.assertFalse(b["evidence"]);self.assertIsNone(b["answer"])
            st,b=post("den andre",candidate);self.assertEqual(st,200);self.assertIsNone(b["answer"])
            self.assertEqual(b["dialogue"],candidate)
            forged=copy.deepcopy(candidate);forged["candidate_context"]["evidence_sha256"][0]="0"*64
            st,b=post("den første",forged);self.assertEqual(st,200);self.assertIsNone(b["answer"]);self.assertFalse(b["evidence"])
            st,b=post("den første",candidate);self.assertEqual(st,200);self.assertEqual(b["answer"],a["content"]["text"])
            self.assertIn("grounded_context",b["dialogue"])
            st,replay=post("Vis kilden",b["dialogue"]);self.assertEqual(st,200);self.assertEqual(replay["evidence"],b["evidence"])
            st,r=post("Forklar "+a["title"])
            self.assertEqual(st,200);self.assertEqual(r["status"],"grounded_answer")
            self.assertTrue(r["dialogue"])
        finally:server.shutdown();server.server_close();thread.join()

    def test_pending_local_links_are_explicitly_unapproved_and_source_bound(self):
        from hashlib import sha256
        from knowledge import citations
        from semantic_links import validate_links,validate_pending_local_links
        from aha_assistant import load_index
        a=fixture("one","Fiktiv Oakland-studie","Hva undersøkte den fiktive Oakland-studien?")
        b=fixture("two","Fiktiv Sandvik-studie","Hva undersøkte den fiktive Sandvik-studien?")
        for row,place in [(a,"Oakland"),(b,"Sandvik")]:
            row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
            row["content"]["text"]="Studien beskriver parker i "+place+". Den gjelder en avgrenset observasjon."
        out,cid=self.corpus([a,b]);rows,_=load_index(out,cid,local_retrieval=True);by={r["id"]:r for r in rows}
        link={"id":"synthetic-proposal","from":a["id"],"to":b["id"],"relation":"related_to",
              "approved":False,"reviewer":"","rationale":"Fiktivt forslag: begge beskriver parker.",
              "rationale_source_urls":sorted({c["source"]["url"] for r in rows for c in citations(r)}),
              "evidence":[dict(record_id=r["id"],start=0,end=len(r["text"]),quote=r["text"],text_sha256=sha256(r["text"].encode()).hexdigest()) for r in rows]}
        bundle={"format":"aha-semantic-links-v1","corpus_id":cid,"links":[link]}
        with self.assertRaises(ValueError):validate_links(bundle,cid,by)
        checked=validate_pending_local_links(bundle,cid,by);self.assertIs(checked[0]["approved"],False)
        for mutate in [lambda x:x["links"][0].update(approved=True),lambda x:x["links"][0]["evidence"][0].update(start=1),
                       lambda x:x["links"][0].update(rationale_source_urls=["https://example.invalid/other"]),
                       lambda x:x["links"][0].update(reviewer="claimed reviewer")]:
            altered=copy.deepcopy(bundle);mutate(altered)
            with self.assertRaises(ValueError):validate_pending_local_links(altered,cid,by)
        path=self.root/"proposed.json";raw=json.dumps(bundle,ensure_ascii=False).encode();path.write_bytes(raw);digest=sha256(raw).hexdigest()
        with self.assertRaises(ValueError):make_server(out,cid,port=0,local_retrieval=True,local_pending_links=path,local_pending_sha256="0"*64)
        server=make_server(out,cid,port=0,local_retrieval=True,local_pending_links=path,local_pending_sha256=digest)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),
                             headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,r=post("Vis foreslåtte faglige forbindelser");self.assertEqual(st,200);self.assertFalse(r["evidence"])
            st,r=post("Forklar "+a["title"]);self.assertEqual(st,200)
            st,p=post("Vis foreslåtte faglige forbindelser",r["dialogue"]);self.assertEqual(st,200)
            self.assertIsNone(p["answer"]);self.assertFalse(p["truth_verified"]);self.assertFalse(p["canonical_write"])
            self.assertEqual(p["knowledge_connections"]["status"],"pending_local_review")
            self.assertEqual(p["knowledge_connections"]["items"][0]["target_id"],b["id"])
            self.assertIs(p["knowledge_connections"]["items"][0]["approved"],False)
            self.assertEqual(p["dialogue"],r["dialogue"]);self.assertEqual(p["evidence"][0],r["evidence"][0])
            forged=copy.deepcopy(r["dialogue"]);forged["grounded_context"]["record_id"]=b["id"]
            st,p=post("Vis foreslåtte faglige forbindelser",forged);self.assertEqual(st,200);self.assertFalse(p["evidence"])
            for left,right in [(a,b),(b,a)]:
                st,c=post(f'Sammenlign «{left["title"]}» og «{right["title"]}»')
                self.assertEqual(st,200);self.assertEqual(c["status"],"grounded_comparison")
                self.assertIsNone(c["answer"]);self.assertNotIn("reviewed_contrast",c)
                prop=c["pending_comparison"]
                self.assertEqual(prop["rationale"],link["rationale"])
                self.assertIs(prop["approved"],False);self.assertFalse(prop["truth_verified"])
                self.assertFalse(prop["canonical_write"]);self.assertEqual(len(c["evidence"]),2)
                self.assertIn("pending_relation_sha256",c["dialogue"]["comparison_context"])
                for q in ["Vis kildene","Hva skiller dem?","Hva henger dette sammen med?"]:
                    st,d=post(q,c["dialogue"]);self.assertEqual(st,200)
                    self.assertEqual(d["pending_comparison"],prop);self.assertEqual(d["evidence"],c["evidence"])
                    self.assertEqual(d["dialogue"],c["dialogue"]);self.assertIsNone(d["answer"])
                for bad in ("fake","omit","change"):
                    tampered=copy.deepcopy(c["dialogue"]);bound=tampered["comparison_context"]
                    if bad=="fake":bound["pending_relation_sha256"]="0"*64
                    elif bad=="omit":bound.pop("pending_relation_sha256")
                    else:bound["evidence_sha256"].reverse()
                    st,d=post("Vis kildene",tampered);self.assertEqual(st,200)
                    self.assertFalse(d["evidence"]);self.assertNotIn("pending_comparison",d)
            path.write_bytes(raw+b" ")
            st,p=post("Vis foreslåtte faglige forbindelser",r["dialogue"]);self.assertEqual(st,503)
            st,p=post("Vis kildene",c["dialogue"]);self.assertEqual(st,503)
        finally:server.shutdown();server.server_close();thread.join()

    def test_same_source_navigation_is_exact_and_not_semantic(self):
        from knowledge_graph import build_graph, related
        from aha_assistant import load_index
        one=fixture();two=fixture("two","Fiktiv annen observasjon","Hva undersøkte den andre fiktive studien?")
        two["source"]=dict(one["source"])
        three=fixture("three","Ny kildeversjon","Hva undersøkte den tredje fiktive studien?")
        three["source"]={**one["source"],"revision":"other"}
        out,cid=self.corpus([one,two,three])
        rows,_=load_index(out,cid,local_retrieval=True)
        with self.assertRaises(ValueError):build_graph(rows)
        graph,records=build_graph(rows,local_retrieval=True)
        self.assertEqual(related(graph,records,one["id"])["related"],[])
        result=related(graph,records,one["id"],same_source_only=True)
        self.assertEqual([x["record_id"] for x in result["related"]],[two["id"]])
        self.assertEqual(result["related"][0]["connections"][0]["relation"],"has_source")
        forged=copy.deepcopy(rows);forged[0]["authorization"]["training_approved"]=True
        with self.assertRaises(ValueError):build_graph(forged,local_retrieval=True)
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),
                             headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,a=post(QUESTION);self.assertEqual(st,200)
            st,b=post("Vis andre notater fra samme kilde",a["dialogue"]);self.assertEqual(st,200)
            self.assertIsNone(b["answer"])
            self.assertEqual(b["dialogue"],a["dialogue"])
            self.assertEqual(b["knowledge_connections"]["status"],"same_source_only")
            self.assertEqual([x["target_id"] for x in b["knowledge_connections"]["items"]],[two["id"]])
            self.assertEqual({x["record_id"] for x in b["evidence"]},{one["id"],two["id"]})
            forged=copy.deepcopy(a["dialogue"]);forged["grounded_context"]["record_id"]=three["id"]
            st,c=post("Vis andre notater fra samme kilde",forged);self.assertEqual(st,200)
            self.assertFalse(c["evidence"])
        finally:server.shutdown();server.server_close();thread.join()

    def test_http_source_replay_and_tampered_context(self):
        out,cid=self.corpus([fixture()])
        server=make_server(out,cid,port=0,local_retrieval=True)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def post(q,ctx=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                conn.request("POST","/api/ask",json.dumps({"question":q,"dialogue":ctx or {}}),
                             headers={"Content-Type":"application/json","X-AHA-Request":"1"})
                r=conn.getresponse();return r.status,json.loads(r.read())
            finally:conn.close()
        try:
            st,a=post(QUESTION);self.assertEqual(st,200);self.assertTrue(a["dialogue"])
            st,b=post("Vis kilden",a["dialogue"]);self.assertEqual(st,200);self.assertEqual(a["evidence"],b["evidence"])
            st,c=post("Hvorfor?",a["dialogue"]);self.assertEqual(st,200);self.assertIsNone(c["answer"])
            forged=copy.deepcopy(a["dialogue"]);forged["grounded_context"]["question"]="Hva fant studien i 2025?"
            st,d=post("Vis kilden",forged);self.assertEqual(st,200);self.assertFalse(d.get("evidence"))
        finally:server.shutdown();server.server_close();thread.join()

    def test_editorial_polarity_records_exact_question_and_full_source(self):
        from role_find import REVIEWED_POLARITY_SELECTOR
        row=fixture()
        note=row["origin"]["local_editorial_summary"]
        body=("Byplanstudien beskriver parker og torg i en bydel. "
              "Den undersøker ikke andre byer. Det er derfor ikke gitt at funnene gjelder andre byer.")
        row["content"]["text"]=body;note["reviewed_paragraph"]=True
        cases=[
          ("Omfatter studien parker og torg i en bydel?","Ja.","Byplanstudien beskriver parker og torg i en bydel."),
          ("Undersøker byplanstudien andre byer?","Nei.","Den undersøker ikke andre byer."),
          ("Vil funnene gjelde en helt annen by?","Uavklart.","Det er derfor ikke gitt at funnene gjelder andre byer.")]
        # 'Undersøker' is a Norwegian finite-verb yes/no question, not a
        # free-form language route.
        note["reviewed_polarities"]=[dict(question=q,answer=a,span=c) for q,a,c in cases]
        out,cid=self.corpus([row])
        for q,a,c in cases:
            r=ask(out,cid,q,local_retrieval=True)
            self.assertEqual(r["status"],"grounded_answer")
            self.assertEqual(r["answer"],a+" "+c)
            self.assertEqual(r["grounded"]["method"],REVIEWED_POLARITY_SELECTOR)
            self.assertEqual(r["evidence"][0]["quote"],body)
            self.assertFalse(r["answer_audit"]["factual_truth_verified"])
            self.assertIsNone(ask(out,cid,q[:-1]+" i 2027?",local_retrieval=True)["answer"])
        self.assertEqual(ask(out,cid,QUESTION,local_retrieval=True)["answer"],body)

    def test_editorial_polarity_rejects_bad_annotations_and_rights(self):
        row=fixture();body="Studien beskriver en park. Den gjelder ett sted."
        row["content"]["text"]=body
        note=row["origin"]["local_editorial_summary"]
        note["reviewed_paragraph"]=True
        good=dict(question="Gjelder studien en park?",answer="Ja.",span="Studien beskriver en park.")
        note["reviewed_polarities"]=[good]
        with self.assertRaises(ValueError):normalize(row)
        for bad in [[],[good,good],[{**good,"span":"beskriver en park."}],[{**good,"answer":"Sann."}],
                    [{**good,"question":"Hva beskriver studien?"}],[{**good,"span":body+" Ny setning."}],
                    [{**good,"question":"Gjelder studien en park??"}],[{**good,"extra":1}]]:
            x=copy.deepcopy(row);x["origin"]["local_editorial_summary"]["reviewed_polarities"]=bad
            with self.subTest(bad=bad),self.assertRaises(ValueError):normalize(x,local_retrieval=True)
        x=copy.deepcopy(row);x["origin"]["local_editorial_summary"]["reviewed_questions"]=[good["question"]]
        with self.assertRaises(ValueError):normalize(x,local_retrieval=True)
        x=copy.deepcopy(row);x["authorization"]["training_approved"]=True
        with self.assertRaises(ValueError):normalize(x,local_retrieval=True)

    def test_editorial_polarity_requires_all_citations_and_competing_records(self):
        from role_find import extract_answer,find_grounded
        from answer_audit import audit
        one=fixture();q="Gjelder studien en park?";note=one["origin"]["local_editorial_summary"]
        one["content"]["text"]="Studien beskriver en park. Den gjelder ett sted."
        note["reviewed_paragraph"]=True
        note["reviewed_polarities"]=[dict(question=q,answer="Ja.",span="Studien beskriver en park.")]
        row=normalize(one,local_retrieval=True)
        self.assertEqual(extract_answer(row,q)["status"],"answered")
        for change in ("missing","label","span"):
            x=copy.deepcopy(row);other=copy.deepcopy(x["evidence"][0])
            entries=other["origin"]["local_editorial_summary"]
            if change=="missing":entries.pop("reviewed_polarities")
            elif change=="label":entries["reviewed_polarities"][0]["answer"]="Nei."
            else:entries["reviewed_polarities"][0]["span"]="Den gjelder ett sted."
            x["evidence"].append(other)
            self.assertEqual(find_grounded([x],q)["status"],"needs_review")
        other=fixture("two",TITLE)
        two=normalize(other,local_retrieval=True)
        self.assertEqual(find_grounded([row,two],q)["status"],"needs_review")
        two["title"]="Fiktiv annen observasjon"
        x=copy.deepcopy(one);x["id"]="synthetic:other";x["group_id"]="synthetic:other";x["title"]="Fiktiv annen park"
        x["content"]["text"]="Rapporten undersøker et torg. Den undersøker ingen park."
        e=x["origin"]["local_editorial_summary"]["reviewed_polarities"][0]
        e.update(answer="Nei.",span="Den undersøker ingen park.")
        other=normalize(x,local_retrieval=True)
        self.assertEqual(find_grounded([row,other],q)["status"],"ambiguous")
        out,cid=self.corpus([one]);res=ask(out,cid,q,local_retrieval=True)
        forged=copy.deepcopy(res);forged["answer"]="Nei. Studien beskriver en park."
        with self.assertRaises(ValueError):audit(forged,[row],q,cid,LOCAL_RETRIEVAL_SCOPE)
        with self.assertRaises(ValueError):audit(res,[row,other],q,cid,LOCAL_RETRIEVAL_SCOPE)

if __name__=="__main__":unittest.main()
