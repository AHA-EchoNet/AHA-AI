import http.client
import copy
import os
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from aha_web import make_server
from freeze_corpus import freeze
from aha_assistant import load_index

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/"corpus"
        self.id=freeze([DEMO],self.root,demo=True)["corpus_id"]
        rows,_=load_index(self.root,self.id,True)
        self.title=rows[0]["title"]
        shutil.rmtree(self.root/"trainer")
        shutil.rmtree(self.root/"evaluation")
        self.server=make_server(self.root,self.id,True,port=0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown();self.server.server_close()
        self.thread.join();self.temp.cleanup()

    def request(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=5)
        try:
            c.request(method,path,body=body,headers=headers or {})
            r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:
            c.close()

    def post(self,data,extra=None):
        headers={"Content-Type":"application/json","X-AHA-Request":"1"}
        headers.update(extra or {})
        return self.request("POST","/api/ask",json.dumps(data),headers)

    def _connection_fixture(self, *, bundle=True, duplicate_title=False, concept_fixture=False,contrast_fixture=False):
        from knowledge_graph import sha
        raw = [json.loads(line) for line in DEMO.read_text().splitlines() if line.strip()]
        template = next(r for r in raw if r["id"]=="demo-4")
        additions = [
            dict(id="synthetic-light",title="Lysenergi",content={"text":"Lysenergi er energi som overføres med lys."}),
            dict(id="synthetic-chlorophyll",title="Klorofyll",content={"text":"Klorofyll absorberer lys."}),
        ]
        if duplicate_title:
            additions.append(dict(id="synthetic-duplicate",title="Fotosyntese",
                                  content={"text":"En separat fiktiv oppføring med samme tittel."}))
        if concept_fixture:
            additions.append(dict(id="synthetic-concept",title="Måle- og prøvebeskrivelse",
                                  content={"text":"I denne prøven: en beskrivelse, ikke et bevis."},
                                  origin={"record_key":"concept:fixture","claim_ids":[],"trace_type":"concept_definition"}))
        if contrast_fixture:
            registered=dict(record_key="synthetic:p1",claim_ids=["claim-test"],
                            trace_type="claim_supported",
                            claim_registry={"path":"data/fagverk/test/chapter/claims.json","revision":"a"*40,
                                            "sha256":"b"*64,"chapter_id":"chapter"},
                            registered_claim_sources=[{"claim_id":"claim-test","sources":[
                                {"source_id":"source-test","url":"https://example.invalid/registered",
                                 "label":"Fiktiv fagkilde","publisher":"Testinstitutt","type":"test",
                                 "source_location":"Testavsnitt 1"}]}])
            additions.extend([
                dict(id="synthetic-claim",title="Kildetest",content={"text":"Kildetest er en fiktiv oppgave."},
                     source={**template["source"],"url":"https://github.com/Paradispartiet/History-Go/blob/"+"a"*40+"/data/fagverk/test/chapter/01.json",
                             "revision":"a"*40},origin=registered),
                dict(id="synthetic-recompute",title="Ny beregning",content={"text":"Ada gjentar beregningen med de samme dataene."}),
                dict(id="synthetic-newstudy",title="Ny undersøkelse",content={"text":"Bo undersøker det samme spørsmålet med nye data."}),
            ])
        raw.extend(dict(template,**change) for change in additions)
        fixture = Path(self.temp.name)/"connections.jsonl"
        fixture.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in raw))
        root=Path(self.temp.name)/"graph-corpus"
        cid=freeze([fixture],root,demo=True)["corpus_id"]
        rows,_=load_index(root,cid,True)
        by_id={r["id"]:r for r in rows}
        def ref(rid):
            text=by_id[rid]["text"]
            return dict(record_id=rid,start=0,end=len(text),quote=text,text_sha256=sha(text.encode()))
        def edge(ident,left,right,relation,rationale):
            return {"id":ident,"from":left,"to":right,"relation":relation,
                    "approved":True,"reviewer":"Synthetic test fixture","rationale":rationale,
                    "evidence":[ref(left),ref(right)]}
        path=Path(self.temp.name)/"links.json"
        links=[edge("light-first","synthetic-light","demo-4","prerequisite_for",
                          "Syntetisk læringssti: lysenergi før fotosyntese."),
                     edge("chlorophyll","demo-4","synthetic-chlorophyll","related_to",
                          "Syntetisk forbindelse mellom lysopptak og prosessen.")]
        if contrast_fixture:
            distinction=edge("data-distinction","synthetic-newstudy","synthetic-recompute","contrasts_with",
                             "I den fiktive øvelsen gjenbruker Ada dataene, mens Bo samler nye data.")
            distinction["rationale_source_urls"]=["https://example.invalid/synthetic-distinction"]
            for ref_item,term in zip(distinction["evidence"],("nye data","samme dataene")):
                start=ref_item["quote"].index(term)
                ref_item.update(start=start,end=start+len(term),quote=term)
            links.append(distinction)
        path.write_text(json.dumps({"format":"aha-semantic-links-v1","corpus_id":cid,"links":links},ensure_ascii=False))
        self.server.shutdown();self.server.server_close();self.thread.join()
        self.server=make_server(root,cid,True,port=0,semantic_demo_bundle=path if bundle else None)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        return root,cid,path

    def _ask_dialogue(self, question, context=None, topic=None):
        status,_,body=self.post({"question":question,"dialogue":context or {},
                                 **({"topic":topic} if topic else {})})
        self.assertEqual(status,200,body)
        return json.loads(body)


    def _local_retrieval_fixture(self, *, navigation_fixture=False):
        from source_review import prepare,batch_local_retrieval
        root=Path(self.temp.name)
        path="data/fagverk/test/demo/01.json"
        src,review=root/"local-source.json",root/"local-review.json"
        raw=json.dumps({"sections":[],"concepts":[{"id":"definition","term":"Prøvebegrep",
            "definition":"En fiktiv definisjon for lokal kildeprøve."},{"id":"other","term":"Kontrollbegrep",
            "definition":"En annen fiktiv definisjon for kontroll."}]},ensure_ascii=False).encode()
        src.write_bytes(raw)
        q=prepare(raw,"fagverk","Paradispartiet/History-Go","a"*40,path)
        q["records"]["concept:definition"].update(local_retrieval_approved=True,factual_reviewed=True,
             public_content=True,rights="Synthetic regression fixture, local only",reviewer="Synthetic fixture",
             group_id="local-only",canonical_fact_ids=["synthetic:local"])
        q["records"]["concept:other"].update(local_retrieval_approved=True,factual_reviewed=True,
             public_content=True,rights="Synthetic regression fixture, local only",reviewer="Synthetic fixture",
             group_id="local-control",canonical_fact_ids=["synthetic:control"])
        review.write_text(json.dumps(q))
        out=root/"local";cid=batch_local_retrieval([(src,review)],out)["corpus_id"]
        pending_kwargs={}
        if navigation_fixture:
            from historygo_text import export
            from freeze_corpus import freeze_local_retrieval
            from test_reviewed_local_questions import fixture
            rows=export(raw,q,None,local_retrieval=True)
            row=fixture("navigation","Fiktiv Oakland-studie","Hva undersøkte den fiktive Oakland-studien?")
            row["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
            row["content"]["text"]="Studien beskriver parker i Oakland. Den registrerer 12 personer i et felles fiktivt prøveområde i 2020. Den gjelder en avgrenset observasjon. Det beviser ikke at alle parker er like."
            row["origin"]["local_editorial_summary"]["reviewed_limit"]="Det beviser ikke at alle parker er like."
            row["origin"]["local_editorial_summary"]["reviewed_polarities"]=[
                dict(question="Gjelder Oakland-studien en avgrenset observasjon?",answer="Ja.",span="Den gjelder en avgrenset observasjon."),
                dict(question="Beviser Oakland-studien at alle parker er like?",answer="Nei.",span="Det beviser ikke at alle parker er like."),
                dict(question="Vil parkene i en annen by være like?",answer="Uavklart.",span="Det beviser ikke at alle parker er like.")]
            rows.append(row)
            other=fixture("navigation-other","Fiktiv Sandvik-studie","Hva undersøkte den fiktive Sandvik-studien?")
            other["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
            other["content"]["text"]="Studien undersøker torg i Sandvik. Den registrerer 14 personer i et felles fiktivt prøveområde i 2020. Den gjelder en annen avgrenset observasjon."
            other["origin"]["local_editorial_summary"]["reviewed_limit"]="Den gjelder en annen avgrenset observasjon."
            rows.append(other)
            third=fixture("navigation-third","Fiktiv nyere byromstudie","Hva undersøkte den fiktive nyere byromstudien?")
            third["source"]["revision"]="test-v3"
            third["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
            third["content"]["text"]="Den tredje studien registrerer 13 personer i et felles fiktivt prøveområde i 2020. Metoden er forskjellig fra de to tidligere observasjonene."
            rows.append(third)
            location=fixture("navigation-location","Fiktiv romlogg","Hva undersøker den fiktive romloggen?")
            location["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
            location["content"]["text"]="Mina er i lesesalen. Nora er i verkstedet."
            rows.append(location)
            for suffix,title,text in [
                ("polarity-positive","Fiktiv grønn nøkkellogg","Linn har en nøkkel. Ole har ikke en nøkkel."),
                ("polarity-negative","Fiktiv rød nøkkellogg","Linn har ikke en nøkkel. Ada har en nøkkel."),
                ("polarity-unknown","Fiktiv kartoversikt","Det er uavklart om Rune har et kart. Lise har et kart.")]:
                state=fixture(suffix,title,"Hva viser "+title+"?")
                state["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
                state["content"]["text"]=text
                rows.append(state)
            area_rows=[]
            for version,value in [("2018","12 345"),("2026","12 000"),("2022","12 200")]:
                area=fixture("synthetic-area-"+version,"Fiktiv arealtabell "+version,
                    "Hva viser den fiktive arealtabellen "+version+"?")
                area["origin"]["local_editorial_summary"]["reviewed_paragraph"]=True
                area["content"]["text"]="Dette er en syntetisk testverdi. Tabellen angir "+value+" kvadratkilometer. Tallet er ikke en virkelig arealstatistikk."
                rows.append(area);area_rows.append(area)
            from test_reviewed_source_reports import fixture as report_fixture
            rows.extend(report_fixture(name,value) for name,value in
                        [("source-report-A","1 200"),("source-report-B","1 180"),("source-report-C","1 450")])
            from test_reviewed_year_scopes import year as year_fixture,YEAR_A,YEAR_B
            rows.extend([year_fixture("year-A","1272",YEAR_A),year_fixture("year-B","1273",YEAR_B)])
            payload=root/"navigation-fixture.jsonl"
            payload.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
            out=root/"local-navigation";cid=freeze_local_retrieval([payload],out)["corpus_id"]
            from hashlib import sha256
            from knowledge import citations
            frozen,_=load_index(out,cid,local_retrieval=True)
            selected=[r for r in frozen if r["id"] in (row["id"],other["id"])]
            assert len(selected)==2
            link={"id":"synthetic-pending","from":row["id"],"to":other["id"],"relation":"related_to",
                  "approved":False,"reviewer":"","rationale":"Fiktivt forslag: sammenlign to avgrensede observasjoner av byrom.",
                  "rationale_source_urls":sorted({c["source"]["url"] for r in selected for c in citations(r)}),
                  "evidence":[dict(record_id=r["id"],start=0,end=len(r["text"]),quote=r["text"],text_sha256=sha256(r["text"].encode()).hexdigest()) for r in selected]}
            link["investigation"]={
                "scenario":"To hypotetiske byrom har ulikt antall besøkende.",
                "alternatives":[
                    {"hypothesis":"Forskjellen kan skyldes åpningstidene.","observation":"Registrer besøk under de samme åpningstidene."},
                    {"hypothesis":"Forskjellen kan skyldes ulike transportmuligheter.","observation":"Registrer tilgjengelig transport under samme tidsrom."}],
                "discriminator":"Sammenlign observasjoner under like betingelser før årsaker vurderes.",
                "limit":"Forslaget fastslår ingen årsak i noen av de fiktive byene."}
            link["evidence_assessment"]={
                "classification":"different_definition",
                "observations":[{"record_id":r["id"],"statement":r["text"].split(". ")[1]+".","source_revision":"test"} for r in selected],
                "comparison":"De fiktive studiene gjelder ulike typer byrom.",
                "revision":"Bevar begge observasjonene og avgrens hvert byrom.",
                "limit":"Dette er ikke en bekreftet påstand om de virkelige byene.",
                "next_check":"Sammenlign observasjonene under definerte betingelser."}
            third_row=next(r for r in frozen if r["id"]==third["id"])
            link["evidence_update"]={
                "record_id":third_row["id"],"statement":third_row["text"].split(". ")[0]+".",
                "source_revision":"test-v3","text_sha256":sha256(third_row["text"].encode()).hexdigest(),
                "source_urls":[c["source"]["url"] for c in citations(third_row)],
                "comparison":"Den tredje fiktive studien har en annen metode.",
                "what_changes":"Ta med den tredje, avgrensede observasjonen.",
                "what_remains":"De tidligere observasjonene bevares som separate resultater.",
                "next_check":"Kontroller at alle observasjoner bruker sammenlignbare definisjoner."}
            link["numeric_observations"]=[]
            for i,obs in enumerate(link["evidence_assessment"]["observations"]+[link["evidence_update"]]):
                import re
                span=re.search(r"\d+ personer",obs["statement"])
                link["numeric_observations"].append(dict(record_id=obs["record_id"],span=span[0],
                    start=span.start(),end=span.end(),unit="people",quantity="registrerte personer",
                    target="prøveområde, 2020",reference="felles fiktivt prøveområde",
                    kind="measurement",method="fiktiv metode "+str(i+1),version="2020",precision="reported_point"))
            area_selected=[r for r in frozen if r["id"] in {a["id"] for a in area_rows[:2]}]
            area_third=next(r for r in frozen if r["id"]==area_rows[2]["id"])
            assert len(area_selected)==2
            area_link={"id":"synthetic-area-link","from":area_rows[0]["id"],"to":area_rows[1]["id"],
                "relation":"related_to","approved":False,"reviewer":"","rationale":"To rent syntetiske tabellverdier.",
                "rationale_source_urls":sorted({c["source"]["url"] for r in area_selected for c in citations(r)}),
                "evidence":[dict(record_id=r["id"],start=0,end=len(r["text"]),quote=r["text"],text_sha256=sha256(r["text"].encode()).hexdigest()) for r in area_selected]}
            area_link["evidence_assessment"]={"classification":"revision",
                "observations":[dict(record_id=r["id"],statement=r["text"].split(". ")[1]+".",source_revision="test") for r in area_selected],
                "comparison":"Testtabellene viser ulike fiktive verdier.","revision":"Behold begge testverdier.",
                "limit":"Ingen reelle tall eller fysisk endring påstås.","next_check":"Kontroller enhet og periode."}
            area_link["evidence_update"]={"record_id":area_third["id"],"statement":area_third["text"].split(". ")[1]+".",
                "source_revision":"test","text_sha256":sha256(area_third["text"].encode()).hexdigest(),
                "source_urls":[c["source"]["url"] for c in citations(area_third)],
                "comparison":"En tredje rent syntetisk tabellverdi.","what_changes":"Behold også den tredje testverdien.",
                "what_remains":"De opprinnelige to verdiene er uendret.","next_check":"Kontroller målegrunnlag og tabellår."}
            area_link["numeric_observations"]=[]
            for obs in area_link["evidence_assessment"]["observations"]+[area_link["evidence_update"]]:
                span=re.search(r"\d+ \d{3} kvadratkilometer",obs["statement"]);version=obs["record_id"][-4:]
                area_link["numeric_observations"].append(dict(record_id=obs["record_id"],span=span[0],start=span.start(),end=span.end(),
                    unit="square_kilometer",quantity="rapportert areal av land og ferskvann",target="Kongeriket Norge",
                    reference="land og ferskvann, ikke hav og fjorder",kind="measurement",
                    method="SSB, rent syntetisk test",version=version,precision="rounded"))
            pending=root/"pending.json";raw=json.dumps({"format":"aha-semantic-links-v1","corpus_id":cid,"links":[link,area_link]},ensure_ascii=False).encode()
            pending.write_bytes(raw);pending_kwargs={"local_pending_links":pending,"local_pending_sha256":sha256(raw).hexdigest()}


        self.server.shutdown();self.server.server_close();self.thread.join()
        self.server=make_server(out,cid,port=0,local_retrieval=True,**pending_kwargs)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        return out,cid

    def test_local_source_pair_natural_fragments_and_anchored_followup(self):
        self._local_retrieval_fixture(navigation_fixture=True)
        pair=self._ask_dialogue("Hva er forskjellen på Oakland og Sandvik?")
        self.assertEqual(pair["status"],"grounded_comparison")
        self.assertEqual(pair["pending_comparison"]["id"],"synthetic-pending")
        self.assertIn("Fiktiv Oakland-studie",pair["message"])
        self.assertFalse(pair["truth_verified"]);self.assertFalse(pair["canonical_write"])
        anchor=self._ask_dialogue("Hva undersøkte den fiktive Oakland-studien?")
        self.assertEqual(anchor["status"],"grounded_answer")
        for q in ["Sammenlign dette med Sandvik","Hvordan skiller dette seg fra Sandvik?",
                  "Hva er forskjellen mellom dette og «Fiktiv Sandvik-studie»?"]:
            follow=self._ask_dialogue(q,anchor["dialogue"])
            self.assertEqual(follow["evidence"],pair["evidence"])
            self.assertEqual(follow["pending_comparison"],pair["pending_comparison"])
            self.assertEqual(self._ask_dialogue("Vis kildene",follow["dialogue"])["evidence"],pair["evidence"])
            self.assertEqual(self._ask_dialogue("Hvilke alternative forklaringer kan vi undersøke?",follow["dialogue"])["pending_investigation"]["relation_id"],"synthetic-pending")
        forged=copy.deepcopy(anchor["dialogue"])
        forged["grounded_context"]["evidence_sha256"]="0"*64
        self.assertNotIn("pending_comparison",self._ask_dialogue("Sammenlign dette med Sandvik",forged))
        for q in ["Sammenlign dette med Sandvik","Sammenlign Oakland og fiktiv",
                  "Sammenlign Oakland og romlogg","Sammenlign Oakland og Sandvik i 2026"]:
            self.assertNotIn("pending_comparison",self._ask_dialogue(q))
        wrong=self._ask_dialogue("Sammenlign dette med romlogg",anchor["dialogue"])
        self.assertEqual(wrong["evidence"],anchor["evidence"])
        self.assertNotIn("pending_comparison",wrong)

    def test_scoped_numeric_source_question_preserves_source_and_bounded_status(self):
        self._local_retrieval_fixture(navigation_fixture=True)
        q="Hvor stort land- og ferskvannsareal oppga SSB for Kongeriket Norge for 2018?"
        r=self._ask_dialogue(q)
        self.assertEqual(r["status"],"dialogue")
        self.assertIsNone(r["answer"])
        self.assertEqual(r["pending_numeric_observation"]["observation"]["span"],"12 345 kvadratkilometer")
        self.assertEqual(r["answer_audit"]["kind"],"source_observation")
        self.assertFalse(r["truth_verified"]);self.assertFalse(r["canonical_write"])
        self.assertIn("kartgrunnlaget",r["message"])
        self.assertIn("syntetisk test",r["message"])
        replay=self._ask_dialogue("Vis kilden",r["dialogue"])
        self.assertEqual(replay["evidence"],r["evidence"])
        wrong=self._ask_dialogue("Hvor stort land- og ferskvannsareal oppga SSB for Fastlands-Norge for 2018?")
        self.assertNotIn("pending_numeric_observation",wrong)
        before=self._ask_dialogue("Hva viser den fiktive arealtabellen 2018?")
        self.assertEqual(before["status"],"grounded_answer")
        pair=self._ask_dialogue('Sammenlign «Fiktiv arealtabell 2018» og «Fiktiv arealtabell 2026»')
        delta=self._ask_dialogue("Regn ut forskjellen mellom kildene",pair["dialogue"])
        self.assertEqual(delta["pending_numeric_comparison"]["pairs"][0]["absolute_difference"],"345")
        self.assertFalse(delta["pending_numeric_comparison"]["approved"])

    def test_natural_numeric_pair_reuses_exact_pending_dialogue(self):
        self._local_retrieval_fixture(navigation_fixture=True)
        q="Hvor mye lavere var arealtallet til SSB for Kongeriket Norge i 2026 enn i 2018?"
        r=self._ask_dialogue(q)
        self.assertIsNone(r["answer"]);self.assertFalse(r["truth_verified"])
        self.assertEqual(r["pending_numeric_query"]["link_id"],"synthetic-area-link")
        self.assertEqual(r["pending_numeric_comparison"]["pairs"][0]["absolute_difference"],"345")
        self.assertIn("Fiktiv arealtabell 2018» har den høyeste",r["message"])
        # A false direction presupposition must not reverse the source values.
        reverse=self._ask_dialogue(q.replace("lavere","høyere"))
        self.assertIn("Fiktiv arealtabell 2018» har den høyeste",reverse["message"])
        again=self._ask_dialogue("Hvor mye lavere?",r["dialogue"])
        self.assertEqual(again["pending_numeric_comparison"],r["pending_numeric_comparison"])
        replay=self._ask_dialogue("Vis kildene",r["dialogue"])
        self.assertEqual(replay["evidence"],r["evidence"])
        bad=self._ask_dialogue(q.replace("Kongeriket Norge","Fastlands-Norge"))
        self.assertNotIn("pending_numeric_query",bad)

    def test_natural_third_pair_replays_only_selected_two(self):
        self._local_retrieval_fixture(navigation_fixture=True)
        q="Hvor mye lavere var arealtallet til SSB for Kongeriket Norge i 2022 enn i 2018?"
        r=self._ask_dialogue(q)
        self.assertTrue(r["pending_numeric_query"]["requires_third"])
        self.assertEqual(r["pending_numeric_comparison"]["pairs"][0]["absolute_difference"],"145")
        self.assertEqual({h["title"] for h in r["evidence"]},{"Fiktiv arealtabell 2018","Fiktiv arealtabell 2022"})
        src=self._ask_dialogue("Vis kildene",r["dialogue"])
        self.assertEqual(src["evidence"],r["evidence"])
        again=self._ask_dialogue("Hvor mye lavere?",r["dialogue"])
        self.assertEqual(again["pending_numeric_comparison"],r["pending_numeric_comparison"])
        forged=copy.deepcopy(r["dialogue"]);forged["comparison_context"]["selected_source_sha256"].reverse()
        self.assertFalse(self._ask_dialogue("Vis kildene",forged)["evidence"])
        all_three=self._ask_dialogue("Hva endrer den tredje kilden?",r["dialogue"])
        self.assertEqual(len(all_three["evidence"]),3)

    def test_third_evidence_updates_exact_prior_pair_without_inventing_approval(self):
        self._local_retrieval_fixture(navigation_fixture=True)
        q="Sammenlign «Fiktiv Oakland-studie» og «Fiktiv Sandvik-studie»"
        first=self._ask_dialogue(q)
        self.assertEqual(first["status"],"grounded_comparison")
        self.assertEqual(len(first["evidence"]),2)
        ctx=first["dialogue"]
        pair=self._ask_dialogue("Hva endrer den nye kilden?",ctx)
        self.assertIn("pending_evidence_assessment",pair)
        update=self._ask_dialogue("Hva endrer den tredje kilden?",pair["dialogue"])
        u=update["pending_evidence_update"]
        self.assertEqual(u["source_revision"],"test-v3")
        self.assertEqual(u["statement"],"Den tredje studien registrerer 13 personer i et felles fiktivt prøveområde i 2020.")
        self.assertEqual(update["evidence"][:2],first["evidence"])
        self.assertEqual(update["evidence"][2]["record_id"],"synthetic:navigation-third")
        self.assertFalse(u["approved"]);self.assertFalse(update["truth_verified"])
        self.assertFalse(update["canonical_write"]);self.assertIsNone(update["answer"])
        self.assertTrue(update["answer_audit"]["third_source_replayed"])
        self.assertIn("third_source_sha256",update["dialogue"]["comparison_context"])
        self.assertEqual(self._ask_dialogue("Vis kildene",update["dialogue"])["evidence"],update["evidence"])
        pair_again=self._ask_dialogue("Hva endrer den nye kilden?",update["dialogue"])
        self.assertEqual(pair_again["evidence"],first["evidence"])
        self.assertEqual(pair_again["dialogue"],ctx)
        bad_third={"comparison_context":dict(update["dialogue"]["comparison_context"],third_source_sha256="0"*64)}
        self.assertFalse(self._ask_dialogue("Vis kildene",bad_third)["evidence"])
        self.assertEqual(self._ask_dialogue("Vis den tredje kilden",update["dialogue"])["evidence"],update["evidence"])
        for key in ("pending_relation_sha256","evidence_sha256"):
            import copy
            bad=copy.deepcopy(ctx)
            bad["comparison_context"][key]="0"*64 if key=="pending_relation_sha256" else ["0"*64,"1"*64]
            rejected=self._ask_dialogue("Har du en tredje kilde?",bad)
            self.assertFalse(rejected["evidence"]);self.assertNotIn("pending_evidence_update",rejected)
        self.assertFalse(self._ask_dialogue("Har du en tredje kilde?",ctx,topic="annet emne")["evidence"])
        self.assertNotIn("pending_evidence_update",self._ask_dialogue("Har du en tredje kilde?"))

    def test_numeric_pair_and_three_are_calculated_not_pre_written(self):
        self._local_retrieval_fixture(navigation_fixture=True)
        first=self._ask_dialogue("Sammenlign «Fiktiv Oakland-studie» og «Fiktiv Sandvik-studie»")
        result=self._ask_dialogue("Regn ut forskjellen mellom kildene",first["dialogue"])
        n=result["pending_numeric_comparison"]
        self.assertEqual(n["pairs"][0]["absolute_difference"],"2")
        self.assertEqual(n["pairs"][0]["unit_label"],"personer")
        self.assertFalse(n["approved"]);self.assertFalse(result["truth_verified"])
        self.assertFalse(result["canonical_write"]);self.assertIsNone(result["answer"])
        self.assertEqual(result["evidence"],first["evidence"])
        third=self._ask_dialogue("Vis den tredje kilden",result["dialogue"])
        result=self._ask_dialogue("Sammenlign tallverdiene",third["dialogue"])
        self.assertEqual(sorted(p["absolute_difference"] for p in result["pending_numeric_comparison"]["pairs"]),["1","1","2"])
        self.assertEqual(result["evidence"],third["evidence"])
        self.assertEqual(self._ask_dialogue("Vis kildene",result["dialogue"])["evidence"],third["evidence"])
        forged={"comparison_context":dict(result["dialogue"]["comparison_context"],third_source_sha256="0"*64)}
        self.assertNotIn("pending_numeric_comparison",self._ask_dialogue("Sammenlign tallverdiene",forged))
        self.assertNotIn("pending_numeric_comparison",self._ask_dialogue("Sammenlign tallverdiene"))

    def test_explicit_local_retrieval_only_http_and_training_isolation(self):
        from aha_assistant import ask,VerifiedIndexCache
        from aha_tokenizer import checked_trainer_rows
        from freeze_corpus import verify
        out,cid=self._local_retrieval_fixture()
        for fn in (lambda:load_index(out,cid),lambda:load_index(out,cid,True),
                   lambda:checked_trainer_rows(out,"train"),lambda:verify(out),
                   lambda:ask(out,cid,"Hva er Prøvebegrep?",local_retrieval=True,predict=lambda _:{}),
                   lambda:make_server(out,cid,True,port=0,local_retrieval=True)):
            with self.assertRaises(ValueError):fn()
        cache=VerifiedIndexCache(out,cid,local_retrieval=True)
        with self.assertRaises(ValueError):cache.read(out,cid)
        status,_,raw=self.request("GET","/api/info")
        self.assertEqual(status,200);info=json.loads(raw)
        self.assertEqual(info["mode"],"local_retrieval_only")
        self.assertFalse(info["draft_available"]);self.assertTrue(info["dialogue_enabled"])
        status,_,raw=self.post({"question":"Hva er Prøvebegrep?","dialogue":{}})
        self.assertEqual(status,200);a=json.loads(raw)
        self.assertEqual(a["status"],"grounded_answer")
        self.assertTrue(a["answer_audit"]["local_retrieval_only"])
        self.assertEqual(a["answer"],"En fiktiv definisjon for lokal kildeprøve.")
        self.assertNotIn("experimental_generation",a)
        state=a["dialogue"];self.assertIn("grounded_context",state)
        status,_,raw=self.post({"question":"Vis kilden","dialogue":state})
        self.assertEqual(status,200);replay=json.loads(raw)
        self.assertEqual(replay["evidence"],a["evidence"])
        self.assertTrue(replay["answer_audit"]["local_retrieval_only"])
        status,_,raw=self.post({"question":"Hvorfor?","dialogue":state})
        self.assertEqual(status,200);self.assertIsNone(json.loads(raw)["answer"])
        self.assertEqual(self.post({"question":"start personøvelse","dialogue":{"exercise":[]}})[0],400)
        _,_,raw=self.post({"question":"Sammenlign Prøvebegrep og Kontrollbegrep","dialogue":{}})
        pair=json.loads(raw);self.assertEqual(pair["status"],"grounded_comparison")
        _,_,raw=self.post({"question":"Vis kildene","dialogue":pair["dialogue"]})
        self.assertEqual(json.loads(raw)["evidence"],pair["evidence"])
        forged=json.loads(json.dumps(state));forged["grounded_context"]["evidence_sha256"]="0"*64
        _,_,raw=self.post({"question":"Vis kilden","dialogue":forged})
        stale=json.loads(raw)
        self.assertEqual(stale["evidence"],[]);self.assertEqual(stale["dialogue"],{})
        status,_,raw=self.post({"question":"Hva er Prøvebegrep?","dialogue":stale["dialogue"]})
        self.assertEqual(status,200);self.assertEqual(json.loads(raw)["status"],"grounded_answer")
        self.assertEqual(self.post({"question":"Hva er Prøvebegrep?","draft":True})[0],400)
        self.assertFalse((out/"trainer").exists())
        index=out/"retrieval/search.jsonl";index.write_bytes(index.read_bytes()+b" ")
        self.assertEqual(self.post({"question":"Hva er Prøvebegrep?"})[0],503)

    def test_two_concept_conversation_replays_both_or_abstains(self):
        self._connection_fixture(concept_fixture=True)
        q="Hva er forskjellen mellom «Måle- og prøvebeskrivelse» og «Lysenergi»?"
        first=self._ask_dialogue(q)
        self.assertEqual(first["status"],"grounded_comparison")
        self.assertIsNone(first["answer"])
        self.assertEqual([e["record_id"] for e in first["evidence"]],["synthetic-concept","synthetic-light"])
        self.assertIn("ikke et bevis",first["evidence"][0]["quote"])
        self.assertEqual(first["answer_audit"]["kind"],"source_comparison")
        self.assertFalse(first["answer_audit"]["factual_truth_verified"])
        replay=self._ask_dialogue("Vis kildene",first["dialogue"])
        self.assertEqual(replay["evidence"],first["evidence"])
        self.assertEqual(replay["answer_audit"]["kind"],"source_replay")
        why=self._ask_dialogue("Hvorfor?",first["dialogue"])
        self.assertIsNone(why["answer"])
        self.assertIn("ikke utlede",why["message"])
        bad={**first["dialogue"]["comparison_context"],"evidence_sha256":["0"*64,"1"*64]}
        refused=self._ask_dialogue("Vis kildene",{"comparison_context":bad})
        self.assertEqual(refused["evidence"],[])
        scoped=self._ask_dialogue("Vis kildene",first["dialogue"],topic="Lysenergi")
        self.assertEqual(scoped["evidence"],[])
        new=self._ask_dialogue("Hva er lysenergi?",first["dialogue"])
        self.assertEqual(new["status"],"grounded_answer")
        missing=self._ask_dialogue("Sammenlign lysenergi og ukjent")
        self.assertEqual(missing["status"],"not_in_source")
        self.assertEqual(missing["evidence"],[])
        self.assertNotIn("experimental_generation",missing)

    def test_registered_claim_chain_preserved_in_source_answer_and_replay(self):
        self._connection_fixture(contrast_fixture=True)
        result=self._ask_dialogue("Hva er kildetest?")
        self.assertEqual(result["status"],"grounded_answer")
        ref=result["evidence"][0]["citations"][0]
        self.assertEqual(ref["origin"]["registered_claim_sources"][0]["sources"][0]["url"],
                         "https://example.invalid/registered")
        self.assertFalse(result["answer_audit"]["factual_truth_verified"])
        replay=self._ask_dialogue("Vis kildene",result["dialogue"])
        self.assertEqual(replay["evidence"],result["evidence"])

    def test_reviewed_comparison_uses_only_bound_contrast_and_replays(self):
        root,cid,path=self._connection_fixture(contrast_fixture=True)
        result=self._ask_dialogue("Hva er forskjellen mellom ny beregning og ny undersøkelse?")
        c=result["reviewed_contrast"]
        self.assertEqual(c["status"],"reviewed_demo_contrast")
        self.assertEqual(c["link_id"],"data-distinction")
        self.assertEqual(c["relation"],"contrasts_with")
        self.assertEqual(c["rationale_source_urls"],["https://example.invalid/synthetic-distinction"])
        self.assertFalse(c["truth_verified"])
        self.assertIsNone(result["answer"])
        self.assertFalse(result["answer_audit"]["factual_truth_verified"])
        self.assertEqual([r["quote"] for r in c["evidence"]],["samme dataene","nye data"])
        self.assertEqual([r["record_id"] for r in c["evidence"]],["synthetic-recompute","synthetic-newstudy"])
        self.assertEqual([r["record_id"] for r in result["evidence"]],["synthetic-recompute","synthetic-newstudy"])
        reverse=self._ask_dialogue("Sammenlign ny undersøkelse og ny beregning")
        self.assertEqual([r["quote"] for r in reverse["reviewed_contrast"]["evidence"]],["nye data","samme dataene"])
        self.assertEqual(reverse["reviewed_contrast"]["rationale"],c["rationale"])
        for q in ("Vis kildene","Hva skiller dem?","Hvorfor?"):
            replay=self._ask_dialogue(q,result["dialogue"])
            self.assertEqual(replay["reviewed_contrast"],c)
            self.assertEqual(replay["evidence"],result["evidence"])
            self.assertIsNone(replay["answer"])
        wrong=dict(result["dialogue"]["comparison_context"],contrast_sha256="0"*64)
        declined=self._ask_dialogue("Vis kildene",{"comparison_context":wrong})
        self.assertEqual(declined["evidence"],[])
        self.assertNotIn("reviewed_contrast",declined)
        unrelated=self._ask_dialogue("Sammenlign fotosyntese og klorofyll")
        self.assertEqual(unrelated["status"],"grounded_comparison")
        self.assertNotIn("reviewed_contrast",unrelated)
        # A different server session has the same corpus but no authorized link.
        self.server.shutdown();self.server.server_close();self.thread.join()
        self.server=make_server(root,cid,True,port=0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        stale=self._ask_dialogue("Hva skiller dem?",result["dialogue"])
        self.assertEqual(stale["evidence"],[])
        self.assertNotIn("reviewed_contrast",stale)
        fresh=self._ask_dialogue("Sammenlign ny beregning og ny undersøkelse")
        self.assertEqual(fresh["status"],"grounded_comparison")
        self.assertNotIn("reviewed_contrast",fresh)
        self.assertNotIn("contrast_sha256",fresh["dialogue"]["comparison_context"])

    def test_reviewed_comparison_source_reference_change_requires_new_question(self):
        root,cid,path=self._connection_fixture(contrast_fixture=True)
        result=self._ask_dialogue("Sammenlign ny beregning og ny undersøkelse")
        bundle=json.loads(path.read_text())
        bundle["links"][-1]["rationale_source_urls"]=["https://example.invalid/revised-source"]
        path.write_text(json.dumps(bundle))
        self.server.shutdown();self.server.server_close();self.thread.join()
        self.server=make_server(root,cid,True,port=0,semantic_demo_bundle=path)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        replay=self._ask_dialogue("Vis kildene",result["dialogue"])
        self.assertEqual(replay["evidence"],[])
        self.assertNotIn("reviewed_contrast",replay)
        fresh=self._ask_dialogue("Sammenlign ny beregning og ny undersøkelse")
        self.assertEqual(fresh["reviewed_contrast"]["rationale_source_urls"],
                         ["https://example.invalid/revised-source"])

    def test_comparison_rejects_unapproved_stale_or_duplicate_links(self):
        from copy import deepcopy
        root,cid,path=self._connection_fixture(contrast_fixture=True)
        bundle=json.loads(path.read_text())
        changes=(
            lambda b:b["links"][-1].update(approved=False),
            lambda b:b["links"][-1].update(rationale_source_urls=["javascript:alert(1)"]),
            lambda b:b["links"][-1].update(rationale_source_urls=["https://user:secret@example.invalid/"]),
            lambda b:b["links"][-1]["evidence"][0].update(text_sha256="0"*64),
            lambda b:b["links"][-1]["evidence"][0].update(quote="invented evidence"),
            lambda b:b["links"].append(dict(b["links"][-1],id="duplicate-contrast")),
            lambda b:b.update(corpus_id="0"*64),
        )
        for change in changes:
            forged=deepcopy(bundle);change(forged)
            path.write_text(json.dumps(forged))
            with self.assertRaises(ValueError):
                make_server(root,cid,True,port=0,semantic_demo_bundle=path)
        path.write_text(json.dumps(bundle))

    def test_comparison_never_unfreezes_evaluation_group(self):
        result=self._ask_dialogue("Hva er forskjellen mellom fotosyntese og tidevann?")
        self.assertEqual(result["status"],"not_in_source")
        self.assertEqual(result["evidence"],[])
        self.assertNotIn("reviewed_contrast",result)
        self.assertEqual(result["dialogue"],{})

    def test_semantic_followup_and_learning_plan(self):
        root,cid,path=self._connection_fixture()
        first=self._ask_dialogue("Hva bruker planter lysenergi til?")
        self.assertEqual(first["answer"],"Til å danne sukker fra vann og karbondioksid.")
        self.assertEqual(first["dialogue"]["title"],"Fotosyntese")
        self.assertEqual(first["dialogue"]["grounded_context"]["record_id"],"demo-4")
        result=self._ask_dialogue("Hva henger dette sammen med?",first["dialogue"])
        conn=result["knowledge_connections"]
        self.assertEqual(conn["status"],"reviewed_connections")
        self.assertEqual({i["title"] for i in conn["items"]},{"Lysenergi","Klorofyll"})
        self.assertEqual({i["direction"] for i in conn["items"]},{"incoming","symmetric"})
        self.assertFalse(result["truth_verified"])
        self.assertIsNone(result["answer"])
        self.assertEqual({e["record_id"] for e in result["evidence"]},
                         {"demo-4","synthetic-light","synthetic-chlorophyll"})
        self.assertEqual(result["dialogue"],{"title":"Fotosyntese","connection_mode":"related",
                          "grounded_context":first["dialogue"]["grounded_context"]})
        follow=self._ask_dialogue("Hva bygger du det på?",result["dialogue"])
        self.assertEqual(follow["evidence"],result["evidence"])
        self.assertIn("kildegrunnlaget",follow["message"])
        plan=self._ask_dialogue("Hva bør jeg lære først?",result["dialogue"])
        self.assertEqual([p["title"] for p in plan["knowledge_connections"]["sequence"]],
                         ["Lysenergi","Fotosyntese"])
        self.assertEqual({e["record_id"] for e in plan["evidence"]},{"demo-4","synthetic-light"})
        follow_plan=self._ask_dialogue("Vis kilden",plan["dialogue"])
        self.assertEqual(follow_plan["evidence"],plan["evidence"])
        self.assertEqual(follow_plan["knowledge_connections"],plan["knowledge_connections"])
        new=self._ask_dialogue("Hva betyr hav på engelsk?",plan["dialogue"])
        self.assertEqual(new["dialogue"]["title"],"Hav")
        self.assertEqual(new["dialogue"]["grounded_context"]["record_id"],"demo-2")
        word_source=self._ask_dialogue("Vis kilden",new["dialogue"])
        self.assertEqual(word_source["evidence"],new["evidence"])
        self.assertEqual(word_source["answer_audit"]["kind"],"source_replay")
        self.assertIsNone(word_source["answer"])
        altered={**new["dialogue"],"grounded_context":{**new["dialogue"]["grounded_context"],"evidence_sha256":"0"*64}}
        refused=self._ask_dialogue("Vis kilden",altered)
        self.assertFalse(refused["evidence"])
        self.assertIsNone(refused["answer"])
        # A related_to edge is not a prerequisite, and no transitive assertion is returned.
        no=self._ask_dialogue("Hva bør jeg lære først?",{"title":"Klorofyll"})
        self.assertEqual(no["knowledge_connections"]["status"],"no_documented_prerequisites")
        self.assertFalse(no["evidence"])

    def test_qualified_concept_keeps_source_in_dialogue(self):
        self._connection_fixture(concept_fixture=True)
        first=self._ask_dialogue("Forklar måle- og prøvebeskrivelse")
        self.assertEqual(first["status"],"grounded_answer")
        self.assertEqual(first["answer"],"I denne prøven: en beskrivelse, ikke et bevis.")
        state=first["dialogue"]
        self.assertEqual(state["grounded_context"]["record_id"],"synthetic-concept")
        self.assertEqual(first["evidence"][0]["citations"][0]["origin"]["trace_type"],"concept_definition")
        again=self._ask_dialogue("Vis kilden",state)
        self.assertEqual(again["evidence"],first["evidence"])
        self.assertEqual(again["answer_audit"]["kind"],"source_replay")
        why=self._ask_dialogue("Hvorfor?",state)
        self.assertIsNone(why["answer"])
        self.assertEqual(why["evidence"],first["evidence"])
        # A graph with reviewed edges on unrelated concepts may not invent a connection.
        connected=self._ask_dialogue("Hva henger dette sammen med?",state)
        self.assertIsNone(connected["answer"])
        self.assertFalse(connected["truth_verified"])

    def test_metadata_not_semantic_fallback_or_forged_anchor(self):
        self._connection_fixture(bundle=False)
        result=self._ask_dialogue("Hva henger dette sammen med?",{"title":"Fotosyntese"})
        self.assertEqual(result["knowledge_connections"]["status"],"metadata_only")
        self.assertTrue(all("metadata" in item and "relation" not in item
                            for item in result["knowledge_connections"]["items"]))
        self.assertIsNone(result["answer"])
        for title in ("Ukjent tittel","Bok"):
            r=self._ask_dialogue("Hva henger dette sammen med?",{"title":title})
            self.assertFalse(r["evidence"])
        for context,topic in (({},None),({"title":"Fotosyntese"},"Bok")):
            r=self._ask_dialogue("Hva henger dette sammen med?",context,topic)
            self.assertFalse(r["evidence"])
            self.assertNotIn("knowledge_connections",r)
        self.assertEqual(self.post({"question":"Hva henger dette sammen med?",
                                    "dialogue":{"title":"Fotosyntese","links":[]}})[0],400)
        for invalid in ({"connection_mode":"plan"},{"title":"Fotosyntese","connection_mode":"invented"}):
            self.assertEqual(self.post({"question":"Vis kilden","dialogue":invalid})[0],400)

    def test_ambiguous_title_never_selects_connection(self):
        self._connection_fixture(duplicate_title=True)
        result=self._ask_dialogue("Hva henger dette sammen med?",{"title":"Fotosyntese"})
        self.assertFalse(result["evidence"])
        self.assertNotIn("knowledge_connections",result)

    def test_exact_grounded_record_disambiguates_existing_reviewed_connections(self):
        self._connection_fixture(duplicate_title=True)
        # Title-only state still refuses to choose between two matching records.
        title_only=self._ask_dialogue("Hva henger dette sammen med?",{"title":"Fotosyntese"})
        self.assertFalse(title_only["evidence"])
        self.assertNotIn("knowledge_connections",title_only)
        # The existing exact subject extraction identifies demo-4, not the
        # irrelevant same-title record. Its reviewed graph edges may be read.
        first=self._ask_dialogue("Hva bruker planter lysenergi til?")
        self.assertEqual(first["status"],"grounded_answer")
        state=first["dialogue"]
        self.assertEqual(state["grounded_context"]["record_id"],"demo-4")
        shown=self._ask_dialogue("Vis kilden",state)
        self.assertIsNone(shown["answer"])
        self.assertEqual(shown["answer_audit"]["kind"],"source_replay")
        self.assertEqual(shown["evidence"],first["evidence"])
        self.assertEqual(shown["dialogue"],state)
        connected=self._ask_dialogue("Hva henger dette sammen med?",state)
        self.assertEqual(connected["knowledge_connections"]["status"],"reviewed_connections")
        self.assertEqual({e["record_id"] for e in connected["evidence"]},
                         {"demo-4","synthetic-light","synthetic-chlorophyll"})
        self.assertFalse(connected["truth_verified"]);self.assertFalse(connected["canonical_write"])
        later=self._ask_dialogue("Vis kilden",connected["dialogue"])
        self.assertEqual(later["evidence"],connected["evidence"])
        self.assertEqual(later["dialogue"]["grounded_context"],state["grounded_context"])
        plan=self._ask_dialogue("Hva bør jeg lære først?",connected["dialogue"])
        self.assertEqual(plan["knowledge_connections"]["status"],"documented_plan")
        # A client cannot forge another same-title graph node or stale evidence.
        for field,value in (("record_id","synthetic-duplicate"),("evidence_sha256","0"*64)):
            bad={**state,"grounded_context":{**state["grounded_context"],field:value}}
            refusal=self._ask_dialogue("Hva henger dette sammen med?",bad)
            self.assertFalse(refusal["evidence"])
            self.assertNotIn("knowledge_connections",refusal)
        stale={**connected["dialogue"],"grounded_context":{
            **state["grounded_context"],"question":"Forklar fotosyntese"}}
        rejected=self._ask_dialogue("Vis kilden",stale)
        self.assertFalse(rejected["evidence"])
        self.assertNotIn("knowledge_connections",rejected)

    def test_graph_bundle_and_index_fail_closed(self):
        root,cid,path=self._connection_fixture()
        wrong=json.loads(path.read_text())
        wrong["links"][0]["approved"]=False
        path.write_text(json.dumps(wrong))
        with self.assertRaises(ValueError):
            make_server(root,cid,True,port=0,semantic_demo_bundle=path)
        # Server has a verified snapshot of the local bundle; every lookup rechecks index bytes.
        index=root/"retrieval"/"search.jsonl"
        index.write_bytes(index.read_bytes()+b" ")
        status,_,body=self.post({"question":"Hva henger dette sammen med?","dialogue":{"title":"Fotosyntese"}})
        self.assertEqual(status,503)
        self.assertEqual(set(json.loads(body)),{"error"})

    @unittest.skipUnless(os.environ.get("AHA_INSIGHT_UPSTREAM"),"Exact pinned upstream checkout not configured")
    def test_actual_existing_insight_conversation(self):
        upstream=Path(os.environ["AHA_INSIGHT_UPSTREAM"])
        self.server.shutdown();self.server.server_close();self.thread.join()
        self.server=make_server(self.root,self.id,True,port=0,insight_demo_root=upstream)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        first=self._ask_dialogue("Vis en innsikt")
        self.assertEqual(first["dialogue"],{"insight_mode":"dialectical"})
        self.assertIsNone(first["answer"])
        self.assertFalse(first["truth_verified"])
        self.assertFalse(first["canonical_write"])
        self.assertFalse(first["persistent_write"])
        panel=first["insight_dialogue"]
        self.assertEqual(panel["relation"],"new_condition")
        self.assertEqual(len(panel["sources"]),4)
        self.assertFalse(panel["model_called"])
        q=self._ask_dialogue("Hva bygger innsikten på?",first["dialogue"])
        self.assertEqual(q["insight_dialogue"]["sources"],panel["sources"])
        self.assertEqual(q["insight_dialogue"]["request_id"],panel["request_id"])
        limits=self._ask_dialogue("Hva er usikkert?",q["dialogue"])
        self.assertTrue(any("ikke grunnlag" in r["text"] for r in limits["insight_dialogue"]["sections"]))
        cross=self._ask_dialogue("Vis en tverrfaglig innsikt",limits["dialogue"])
        self.assertEqual(cross["dialogue"],{"insight_mode":"cross_domain"})
        self.assertEqual(cross["insight_dialogue"]["relation"],"equivalent")
        self.assertEqual(len([s for s in cross["insight_dialogue"]["sections"] if "Hypotese " in s["label"]]),2)
        test=self._ask_dialogue("Hvordan kan vi teste det?",cross["dialogue"])
        self.assertTrue(any("Ubekreftet forutsetning" == s["label"] for s in test["insight_dialogue"]["sections"]))
        self.assertEqual(test["insight_dialogue"]["worksheet_sha256"],cross["insight_dialogue"]["worksheet_sha256"])
        self.assertEqual(test["insight_dialogue"]["sources"],cross["insight_dialogue"]["sources"])
        repeat=self._ask_dialogue("Vis en gjentatt observasjon",test["dialogue"])
        self.assertIn("ingen ny innsikt",repeat["message"])
        self.assertFalse(repeat["insight_dialogue"]["sources"])
        self.assertNotIn("request_id",repeat["insight_dialogue"])
        normal=self._ask_dialogue("Hva betyr hav på engelsk?",repeat["dialogue"])
        self.assertEqual(normal["answer"],"sea")
        self.assertEqual(normal["dialogue"],{"title":"Hav"})
        self.assertNotIn("insight_dialogue",normal)
        unsupported=self._ask_dialogue("Vis en innsikt om privat notat",first["dialogue"])
        self.assertNotIn("insight_dialogue",unsupported)

    @unittest.skipUnless(os.environ.get("AHA_INSIGHT_UPSTREAM"),"Exact pinned upstream checkout not configured")
    def test_insight_tampered_upstream_is_rejected(self):
        source=Path(os.environ["AHA_INSIGHT_UPSTREAM"])
        altered=Path(self.temp.name)/"altered"
        shutil.copytree(source/"js",altered/"js")
        gate=altered/"js"/"ahaInsightQualityGateV2.js"
        gate.write_bytes(gate.read_bytes()+b" ")
        import subprocess
        with self.assertRaises(subprocess.CalledProcessError):
            make_server(self.root,self.id,True,port=0,insight_demo_root=altered)

    def test_page_and_assets(self):
        status,headers,body=self.request("GET","/")
        self.assertEqual(status,200)
        self.assertIn(b"AHA",body)
        self.assertIn("frame-ancestors 'none'",headers["Content-Security-Policy"])
        self.assertEqual(self.request("GET","/app.js")[0],200)
        self.assertEqual(self.request("GET","/style.css")[0],200)
        self.assertEqual(self.request("GET","/../knowledge.py")[0],404)

    def test_demo_and_source_lookup(self):
        info=json.loads(self.request("GET","/api/info")[2])
        self.assertEqual(info["mode"],"demo")
        self.assertFalse(info["draft_available"])
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        result=json.loads(body)
        self.assertEqual(result["status"],"sources_found")
        self.assertIsNone(result["answer"])
        self.assertTrue(result["evidence"])

    def test_answer_audit_failure_returns_no_partial_answer(self):
        from unittest.mock import patch
        with patch("aha_assistant.audit",side_effect=ValueError("Private source details")):
            status,headers,body=self.post({"question":self.title})
        self.assertEqual(status,503)
        self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertNotIn(b"Private source details",body)
        self.assertEqual(set(json.loads(body)),{"error"})
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        result=json.loads(body)
        self.assertTrue(result["answer_audit"]["source_binding_checked"])
        self.assertFalse(result["answer_audit"]["factual_truth_verified"])

    def test_warm_index_rejects_tampering_without_serving_stale_sources(self):
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        original=json.loads(body)
        index=self.root/"retrieval"/"search.jsonl"
        raw=index.read_bytes()
        index.write_bytes(raw+b" ")
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,503)
        self.assertEqual(set(json.loads(body)),{"error"})
        index.write_bytes(raw)
        status,_,body=self.post({"question":self.title})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body),original)

    def test_abstention(self):
        status,_,body=self.post({"question":"kvantebananzxyz"})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)["status"],"no_relevant_source")

    def test_untrusted_origins(self):
        self.assertEqual(self.post({"question":"Bok"},{"Origin":"https://external.invalid"})[0],403)
        self.assertEqual(self.request("GET","/",headers={"Host":"external.invalid"})[0],403)
        self.assertEqual(self.request("POST","/api/ask","{}",{"Content-Type":"application/json"})[0],403)

    def test_bad_payload(self):
        self.assertEqual(self.post({"question":""})[0],400)
        self.assertEqual(self.post({"question":"x"*2001})[0],400)
        self.assertEqual(self.post({"question":"Bok","draft":True})[0],400)
        self.assertEqual(self.post({"question":"x"*20000})[0],413)

    def memory(self,action,session=None,**fields):
        data={"action":action,**fields}
        if session is not None:data["session"]=session
        status,_,body=self.request("POST","/api/memory",json.dumps(data),
                                  {"Content-Type":"application/json","X-AHA-Request":"1"})
        return status,json.loads(body)

    def test_memory_session_isolation_and_corrections(self):
        one=self.memory("open")[1]["session"]
        two=self.memory("open")[1]["session"]
        fields={"subject":"koppen","field":"farge"}
        self.assertEqual(self.memory("save",one,**fields,value="rød",source_excerpt="rød",
                                     confirmed=False,replace=False)[0],400)
        self.assertEqual(self.memory("save",one,**fields,value="rød",source_excerpt="rød",
                                     confirmed=True,replace=False)[1]["status"],"remembered")
        self.assertEqual(self.memory("recall",two,**fields,when="current")[1]["status"],"not_found")
        self.assertEqual(self.memory("save",one,**fields,value="blå",source_excerpt="blå",
                                     confirmed=True,replace=True)[1]["status"],"corrected")
        self.assertEqual(self.memory("recall",one,**fields,when="original")[1]["value"],"rød")
        self.assertEqual(self.memory("recall",one,**fields,when="current")[1]["value"],"blå")
        self.assertEqual(self.memory("forget",one,**fields,confirmed=False)[0],400)
        self.assertEqual(self.memory("forget",one,**fields,confirmed=True)[1]["entries"],2)
        self.assertEqual(self.memory("history",one,**fields)[1]["events"],[])
        self.assertEqual(self.memory("close",one)[1]["status"],"closed")
        self.assertEqual(self.memory("recall",one,**fields,when="current")[1]["status"],"session_missing")

    def test_memory_requires_same_origin_and_post(self):
        self.assertEqual(self.request("GET","/api/memory")[0],404)
        self.assertEqual(self.request("POST","/api/memory","{}",{"Content-Type":"application/json"})[0],403)
        self.assertEqual(self.request("POST","/api/memory",'{"action":"open"}',
            {"Content-Type":"application/json","X-AHA-Request":"1","Origin":"https://external.invalid"})[0],403)

    def test_memory_idle_expiry(self):
        from memory_sessions import MemorySessions,IDLE_SECONDS
        clock=[0]
        sessions=MemorySessions(clock=lambda:clock[0])
        token=sessions.operate({"action":"open"})["session"]
        clock[0]=IDLE_SECONDS
        self.assertEqual(sessions.operate({"action":"close","session":token})["status"],"session_missing")

    def test_explicit_memory_answer_separate_from_knowledge(self):
        from unittest.mock import patch
        one=self.memory("open")[1]["session"]
        two=self.memory("open")[1]["session"]
        fields={"subject":"koppen","field":"farge"}
        for value,replace in [("rød",False),("blå",True)]:
            self.memory("save",one,**fields,value=value,source_excerpt="Fargen er "+value,
                        confirmed=True,replace=replace)
        def query(token,when):
            return {"memory_query":{"session":token,**fields,"when":when}}
        with patch("aha_web.ask",side_effect=AssertionError("Retrieval must not run")) as ask:
            for when,value in [("current","blå"),("original","rød")]:
                status,_,body=self.post(query(one,when))
                self.assertEqual(status,200)
                result=json.loads(body)
                self.assertEqual(result["status"],"memory_answer")
                self.assertEqual(result["answer"],value)
                self.assertEqual(result["answer_origin"],"session_memory")
                self.assertEqual(result["evidence"],[])
                self.assertIn(value,result["memory"]["source_excerpt"])
                self.assertNotIn("experimental_generation",result)
            missing=json.loads(self.post(query(two,"current"))[2])
            self.assertEqual(missing["status"],"memory_not_found")
            self.assertIsNone(missing["answer"])
            self.assertEqual(self.post({**query(one,"current"),"question":"Bok"})[0],400)
            self.assertEqual(self.post({**query(one,"current"),"draft":True})[0],400)
            ask.assert_not_called()
        ordinary=json.loads(self.post({"question":self.title})[2])
        self.assertNotIn("memory",ordinary)
        self.memory("forget",one,**fields,confirmed=True)
        self.assertEqual(json.loads(self.post(query(one,"original"))[2])["status"],"memory_not_found")
        self.memory("close",one)
        self.assertEqual(json.loads(self.post(query(one,"current"))[2])["status"],"memory_session_missing")

    def test_contextual_memory_followups_rotate_and_isolate(self):
        from unittest.mock import patch
        one=self.memory("open")[1]["session"]
        two=self.memory("open")[1]["session"]
        fields={"subject":"koppen","field":"farge"}
        for value,replace in [("rød",False),("blå",True)]:
            self.memory("save",one,**fields,value=value,source_excerpt=value,
                        confirmed=True,replace=replace)
        def follow(token,anchor,question):
            return json.loads(self.post({"memory_followup":dict(session=token,anchor=anchor,question=question)})[2])
        with patch("aha_web.ask",side_effect=AssertionError("Unexpected retrieval")) as ask:
            first=json.loads(self.post({"memory_query":dict(session=one,**fields,when="current")})[2])
            anchor=first["context_anchor"]
            self.assertEqual(follow(two,anchor,"Hva var det før?")["status"],"context_stale")
            self.assertEqual(follow(one,anchor,"Hva mener du?")["status"],"context_clarify")
            second=follow(one,anchor,"Hva var det opprinnelig?")
            self.assertEqual(second["answer"],"rød")
            self.assertNotEqual(second["context_anchor"],anchor)
            self.assertEqual(follow(one,anchor,"Hva er det nå?")["status"],"context_stale")
            third=follow(one,second["context_anchor"],"Hva er det nå?")
            self.assertEqual(third["answer"],"blå")
            self.assertEqual(third["memory"]["subject"],"koppen")
            self.memory("save",one,**fields,value="grønn",source_excerpt="grønn",confirmed=True,replace=True)
            self.assertEqual(follow(one,third["context_anchor"],"Hva er det nå?")["status"],"context_stale")
            fresh=json.loads(self.post({"memory_query":dict(session=one,**fields,when="current")})[2])
            self.memory("forget",one,**fields,confirmed=True)
            self.assertEqual(follow(one,fresh["context_anchor"],"Hva var det før?")["status"],"context_stale")
            self.memory("close",one)
            self.assertEqual(follow(one,fresh["context_anchor"],"Hva er det nå?")["status"],"memory_session_missing")
            ask.assert_not_called()

    def test_context_followup_invalid_payload_and_expiry(self):
        from memory_sessions import MemorySessions,IDLE_SECONDS
        token=self.memory("open")[1]["session"]
        self.assertEqual(self.post({"memory_followup":dict(session=token,anchor="a",question="Hva er det nå?"),"draft":True})[0],400)
        self.assertEqual(self.post({"memory_followup":dict(session=token,anchor=1,question="x")})[0],400)
        clock=[0]
        s=MemorySessions(clock=lambda:clock[0])
        t=s.operate({"action":"open"})["session"]
        s.operate(dict(action="save",session=t,subject="x",field="y",value="z",
                       source_excerpt="z",confirmed=True,replace=False))
        anchor=s.answer(dict(session=t,subject="x",field="y",when="current"))["context_anchor"]
        clock[0]=IDLE_SECONDS
        self.assertEqual(s.followup(dict(session=t,anchor=anchor,question="Hva er det nå?"))["status"],"memory_session_missing")
        self.assertEqual(s.focus,{})

    def test_invalid_memory_selector(self):
        token=self.memory("open")[1]["session"]
        self.assertEqual(self.post({"memory_query":{"session":token}})[0],400)
        self.assertEqual(self.post({"memory_query":{"session":token,"subject":"x","field":"y","when":"unknown"}})[0],400)
        self.assertEqual(self.post({"memory_query":{"session":token,"subject":"x","field":"y","when":"current"}},
                                   {"Origin":"https://external.invalid"})[0],403)

    def test_intent_memory_suggestion_does_not_read(self):
        from unittest.mock import patch
        with patch("aha_web.ask",side_effect=AssertionError("Unexpected retrieval")) as ask, \
             patch("memory_sessions.MemorySessions.answer",side_effect=AssertionError("Unexpected recall")) as recall:
            for text,route in [("Hva husker du om «koppen»: «farge»?","memory_confirm"),
                               ("Glem koppen","memory_clarify"),
                               ("Skriv et utkast til en novelle","draft_opt_in")]:
                status,_,body=self.post({"question":text})
                self.assertEqual(status,200)
                result=json.loads(body)
                self.assertEqual(result["intent"]["route"],route)
                self.assertIsNone(result["answer"])
                self.assertEqual(result["evidence"],[])
            ask.assert_not_called()
            recall.assert_not_called()
        result=json.loads(self.post({"question":self.title})[2])
        self.assertEqual(result["intent"]["route"],"knowledge")


    def test_insight_demo_disabled_by_default_and_rejects_user_input(self):
        info=json.loads(self.request("GET","/api/info")[2])
        self.assertFalse(info["insight_demo_available"])
        headers={"Content-Type":"application/json","X-AHA-Request":"1"}
        def post(data,extra=None):
            return self.request("POST","/api/insight-demo",json.dumps(data),{**headers,**(extra or {})})
        self.assertEqual(post({"action":"preview"})[0],404)
        self.assertEqual(post({"action":"preview","question":"private"})[0],400)
        self.assertEqual(post({"action":"preview","session":"private"})[0],400)
        self.assertEqual(post({"action":"preview"},{"Origin":"https://external.invalid"})[0],403)
        self.assertEqual(self.request("GET","/api/insight-demo")[0],404)


    def test_reading_lab_disabled_by_default(self):
        info=json.loads(self.request("GET","/api/info")[2])
        self.assertFalse(info["reading_demo_available"])
        headers={"Content-Type":"application/json","X-AHA-Request":"1"}
        self.assertEqual(self.request("POST","/api/reading-demo","{}",headers)[0],404)
        self.assertEqual(self.request("GET","/api/reading-demo")[0],404)
        self.assertEqual(self.request("POST","/api/reading-demo","{}",{**headers,"Origin":"https://external.invalid"})[0],403)


if __name__=="__main__":
    import sys
    if sys.argv[1:] in (["--comparison-smoke-server"],["--local-retrieval-smoke-server"]):
        fixture=WebTests()
        fixture.setUp()
        try:
            if sys.argv[1:]==["--local-retrieval-smoke-server"]: fixture._local_retrieval_fixture(navigation_fixture=True)
            else: fixture._connection_fixture(contrast_fixture=True)
            print(f"http://127.0.0.1:{fixture.server.server_port}",flush=True)
            # Serve exactly the synthetic test fixture until the existing
            # workflow terminates this process.
            threading.Event().wait()
        finally:
            fixture.tearDown()
    else:
        unittest.main()
