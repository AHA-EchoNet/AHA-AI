"""Local HTTP conversation checks, with a marked predictor spy for routing only."""
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from aha_web import make_server
from freeze_corpus import freeze

DEMO = Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"
A = "Kilde A (morgen, måling): Prøven er varm."
B = "Kilde B (kveld, anslag): Prøven er ikke varm."


class DialogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)/"corpus"
        cid = freeze([DEMO], root, demo=True)["corpus_id"]
        cls.prompts = []

        def predict(prompt):
            cls.prompts.append(prompt)
            return dict(continuation="TESTUTKAST", valid_utf8=True)

        cls.server = make_server(root, cid, True, 0, predict, lambda p: len(p)<120)
        thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def setUp(self):
        self.state = {}
        self.prompts.clear()

    def ask(self, question, expected=200, **options):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        data = {"question": question, "dialogue": self.state, **options}
        try:
            conn.request("POST", "/api/ask", json.dumps(data),
                         {"Content-Type":"application/json","X-AHA-Request":"1"})
            res = conn.getresponse()
            payload = json.loads(res.read())
            self.assertEqual(res.status, expected, payload)
            self.state = payload.get("dialogue", {})
            return payload
        finally:
            conn.close()

    def test_insight_dialogue_disabled_rejects_model_and_forged_state(self):
        for q in ("Vis en innsikt","Vis en tverrfaglig innsikt","Vis en gjentatt observasjon"):
            r=self.ask(q)
            self.assertIn("ikke aktivert",r["message"])
            self.assertNotIn("insight_dialogue",r)
        self.assertIn("Slå av",self.ask("Vis en innsikt",draft=True)["message"])
        self.assertFalse(self.prompts)
        self.assertIn("Tøm emnefeltet",self.ask("Vis en innsikt",topic="Bok")["message"])
        for context in ({"insight_mode":"unapproved"},{"insight_mode":"dialectical","title":"Bok"},
                        {"insight_mode":"cross_domain","user_text":"private"},{"extra":"unverified"}):
            self.ask("Vis en innsikt",expected=400,dialogue=context)

    def test_insight_route_only_passes_fixed_enums(self):
        from academy_dialogue import respond
        calls=[]
        def fake(mode,follow):
            calls.append((mode,follow))
            return {"status":"dialogue","dialogue":{"insight_mode":mode},"evidence":[]}
        def search(question,scope):
            return {"status":"no_relevant_source","evidence":[],"answer":None}
        first=respond("Vis en innsikt",{},None,False,None,None,search,insight=fake)
        state=first["dialogue"]
        for q,expected in (("Hva bygger du det på?","sources"),("Hva er usikkert?","limits"),
                           ("Hvordan kan vi teste det?","test")):
            respond(q,state,None,False,None,None,search,insight=fake)
            self.assertEqual(calls[-1],("dialectical",expected))
        count=len(calls)
        for q in ("Ikke vis en innsikt","Vis en innsikt om min private journal",
                  "Hva er usikkert med bankkontoen min?","Hva betyr hav på engelsk?"):
            r=respond(q,state,None,False,None,None,search,insight=fake)
            self.assertEqual(r["dialogue"],{})
        self.assertEqual(len(calls),count)
        self.assertEqual(respond("Avslutt innsiktsøvelse",state,None,False,None,None,search,insight=fake)["dialogue"],
                         {"turns":[]})

    def test_source_followup(self):
        first = self.ask("Hva er fotosyntese?")
        self.assertIn("lysenergi", first["evidence"][0]["quote"])
        next_turn = self.ask("Hva bygger du det på?")
        self.assertEqual(first["status"],"grounded_answer")
        # The direct answer uses audited extraction, the source-list follow-up
        # uses lexical retrieval. Ranking metadata can differ; attribution cannot.
        for key in ("record_id","title","kind","quote","citations"):
            self.assertEqual(first["evidence"][0][key],next_turn["evidence"][0][key])
        self.assertTrue(next_turn["answer_audit"]["source_binding_checked"])

    def test_topic_description_followup_is_an_audited_answer(self):
        for q in ("Forklar mer","Kan du forklare litt mer?","Hva vet vi om dette?","Fortell mer"):
            with self.subTest(q=q):
                first=self.ask("Hva er fotosyntese?")
                self.assertEqual(first["status"],"grounded_answer")
                following=self.ask(q)
                self.assertEqual(following["status"],"grounded_answer")
                self.assertEqual(following["answer"],first["answer"])
                self.assertEqual(following["evidence"],first["evidence"])
                self.assertTrue(following["answer_audit"]["extraction_replayed"])
                self.assertFalse(following["answer_audit"]["factual_truth_verified"])
                self.assertFalse(self.prompts)

    def test_mechanism_followup_reuses_the_verified_relation(self):
        from academy_dialogue import respond
        from aha_assistant import ask
        from knowledge import split_for
        import copy
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            rows=[json.loads(line) for line in DEMO.read_text(encoding="utf8").splitlines()]
            source=copy.deepcopy(next(r for r in rows if r["id"]=="demo-4"))
            group=next(g for i in range(100) if split_for(g:=f"mechanism74:{i}")=="train")
            source.update(id="demo-mechanism74",title="Køavvikling",group_id=group,
                content={"text":"Skiltene bidrar til køavvikling gjennom tydelig veiledning."})
            records=root/"synthetic.jsonl"
            records.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in [*rows,source]))
            corpus=root/"corpus"
            cid=freeze([records],corpus,demo=True)["corpus_id"]
            def search(q,scope):
                return ask(corpus,cid,q,True,topic=scope)
            for q in ("Hvorfor?","Hvordan skjer det?","Hvordan virker det?"):
                with self.subTest(q=q):
                    first=respond("Hva er køavvikling?",{},None,False,None,None,search)
                    self.assertEqual(first["status"],"grounded_answer")
                    following=respond(q,first["dialogue"],None,False,None,None,search)
                    self.assertEqual((following["status"],following["answer"]),
                        ("grounded_answer","Gjennom tydelig veiledning."))
                    self.assertEqual(following["evidence"],first["evidence"])
                    self.assertFalse(following["answer_audit"]["factual_truth_verified"])
        self.ask("Hva er fotosyntese?")
        no_cause=self.ask("Hvorfor?")
        self.assertIsNone(no_cause["answer"])
        self.assertIn("ikke en entydig",no_cause["message"])

    def test_instrument_purpose_followup_is_replayed_from_the_same_source(self):
        first=self.ask("Hva bruker planter til å danne sukker fra vann og karbondioksid?")
        self.assertEqual(first["answer"],"Lysenergi.")
        self.assertIn("grounded_context",self.state)
        for q in ("Hva brukes det til?","Og hva brukes dette til?","Hva bruker de det til?"):
            with self.subTest(q=q):
                following=self.ask(q)
                self.assertEqual((following["status"],following["answer"]),
                  ("grounded_answer","Til å danne sukker fra vann og karbondioksid."))
                self.assertEqual(following["evidence"],first["evidence"])
                self.assertTrue(following["answer_audit"]["extraction_replayed"])
                self.assertFalse(self.prompts)

    def test_instrument_followup_rejects_forged_missing_or_wrong_topic_state(self):
        first=self.ask("Hva bruker planter til å danne sukker fra vann og karbondioksid?")
        saved=self.state
        forged={**saved,"grounded_context":{**saved["grounded_context"],"evidence_sha256":"0"*64}}
        self.state=forged
        r=self.ask("Hva brukes det til?")
        self.assertIsNone(r["answer"]);self.assertFalse(r["evidence"])
        self.assertIn("samme kildegrunnlaget",r["message"])
        self.state=saved
        r=self.ask("Hva brukes det til?",topic="Bok")
        self.assertIsNone(r["answer"]);self.assertFalse(r["evidence"])
        self.state=saved
        r=self.ask("Hva brukes det til?",draft=True)
        self.assertIsNone(r["answer"]);self.assertIn("Slå av",r["message"]);self.assertFalse(self.prompts)
        self.state=saved
        self.ask("Hvor ligger Akershus festning?")
        self.assertNotIn("grounded_context",self.state)
        self.assertIsNone(self.ask("Hva brukes det til?")["answer"])
        self.state={**saved,"grounded_context":{**saved["grounded_context"],"extra":True}}
        self.ask("Hva brukes det til?",expected=400)

    def test_instrument_followup_refuses_changed_verified_source_revision(self):
        from academy_dialogue import respond
        from aha_assistant import ask
        import copy
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            rows=[json.loads(line) for line in DEMO.read_text(encoding="utf8").splitlines()]
            def make(name,changed):
                data=copy.deepcopy(rows)
                if changed:
                    row=next(x for x in data if x["id"]=="demo-4")
                    row["source"]["revision"]="demo-new-revision"
                path=root/(name+".jsonl")
                path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in data))
                folder=root/name
                commit=freeze([path],folder,demo=True)["corpus_id"]
                return lambda q,scope:ask(folder,commit,q,True,topic=scope)
            previous=make("old",False)
            latest=make("new",True)
            first=respond("Hva bruker planter til å danne sukker fra vann og karbondioksid?",
                          {},None,False,None,None,previous)
            self.assertEqual(first["answer"],"Lysenergi.")
            result=respond("Hva brukes det til?",first["dialogue"],None,False,None,None,latest)
            self.assertIsNone(result["answer"]);self.assertFalse(result["evidence"])
            self.assertIn("samme kildegrunnlaget",result["message"])

    def test_place_followups_retain_exact_sources(self):
        for q in ("Og hvilken by er det?", "Hvor ligger det?",
                  "Hvilken by ligger stedet i?", "Og hvilken by er den i?"):
            with self.subTest(question=q):
                first = self.ask("Hvor ligger Akershus festning?")
                follow = self.ask(q)
                self.assertEqual(follow["status"], "sources_found")
                self.assertIsNone(follow["answer"])
                self.assertEqual(first["evidence"], follow["evidence"])
                self.assertIn(first["evidence"][0]["quote"], follow["message"])
                self.assertTrue(follow["answer_audit"]["source_binding_checked"])
                self.assertFalse(follow["answer_audit"]["factual_truth_verified"])
                self.assertEqual(self.state, {"title": "Akershus festning"})

    def test_place_followup_does_not_guess_or_reuse_stale_context(self):
        self.assertIn("Hvilket sted", self.ask("Hvilken by er det?")["message"])
        self.ask("Hva er fotosyntese?")
        r = self.ask("Hvilken by er det?")
        self.assertEqual(r["status"], "dialogue")
        self.assertFalse(r["evidence"])
        self.ask("Hvor ligger Akershus festning?")
        self.ask("Hvor mange bor i Tokyo?")
        self.assertFalse(self.ask("Hvor ligger det?")["evidence"])
        self.ask("Hvor ligger Akershus festning?")
        self.assertFalse(self.ask("Hvor ligger det?", topic="Bok")["evidence"])
        self.assertFalse(self.ask("Hvor ligger det?", dialogue={"title": "Akershus"})["evidence"])

    def test_place_followup_does_not_consume_explicit_topic_or_negation(self):
        self.ask("Hvor ligger Akershus festning?")
        r = self.ask("Og hvilken by ligger Bergen i?")
        self.assertNotIn("Akershus festning", [x["title"] for x in r["evidence"]])
        self.ask("Hvor ligger Akershus festning?")
        r = self.ask("Ikke si hvilken by det er.")
        self.assertNotIn("Akershus festning", [x["title"] for x in r["evidence"]])

    def test_place_followup_keeps_observation_review(self):
        self.ask(A)
        self.ask(B)
        before = self.state.copy()
        r = self.ask("Hvor ligger det?")
        self.assertFalse(r["evidence"])
        self.assertEqual(self.state, before)
        self.assertIn("Endre bare", self.ask("Hva bør vi teste?")["message"])

    def test_place_followup_no_model_inference(self):
        self.ask("Hvor ligger Akershus festning?")
        self.prompts.clear()
        r = self.ask("Og hvilken by er det?", draft=True)
        self.assertFalse(self.prompts)
        self.assertFalse(r["evidence"])
        self.assertIn("Slå av", r["message"])
        self.assertEqual(self.state, {"title": "Akershus festning"})

    def test_place_followup_refuses_ambiguous_and_unlocated_sources(self):
        from academy_dialogue import respond
        title = "Fiktiv bygning"
        hit = dict(title=title, kind="place", quote=title + " ligger i Eksempelby.")
        def run(*hits):
            def search(question, topic):
                self.assertEqual((question, topic), (title, title))
                return dict(status="sources_found", evidence=list(hits), answer=None)
            return respond("Hvor ligger det?", {"title":title}, None, False, None, None, search)
        for hits in ((hit, dict(hit, quote=title+" ligger i Annenby.")),
                     (dict(hit, title="Fiktiv bygning 2"),),
                     (dict(hit, quote="Bygningen ble restaurert i 1920."),),
                     (dict(hit, quote=title+" ligger i Eksempelby. "+title+" ligger i Annenby."),)):
            with self.subTest(hits=hits):
                r=run(*hits)
                self.assertEqual(r["status"], "dialogue")
                self.assertFalse(r["evidence"])
                self.assertIsNone(r["answer"])

    def test_unknown_resets(self):
        self.ask("Hva er fotosyntese?")
        self.assertFalse(self.ask("Hvem vant VM i 1966?")["evidence"])
        self.assertIn("Hvilket emne", self.ask("Hva vet vi?")["message"])

    def test_date_not_in_source(self):
        result = self.ask("Når ble Akershus festning bygget?")
        self.assertIn("ikke fastslå", result["message"])
        self.assertIsNone(result["answer"])

    def test_change_subject(self):
        self.ask("Hva er fotosyntese?")
        self.ask("Hvor ligger Akershus festning?")
        result = self.ask("Vis kilden")
        self.assertIn("Oslofjorden", result["evidence"][0]["quote"])

    def test_scope_change(self):
        self.ask("Hva er fotosyntese?")
        self.assertFalse(self.ask("Hvorfor?", topic="Bok")["evidence"])

    def test_conflicting(self):
        self.ask(A)
        result = self.ask(B)
        self.assertEqual(result["review"]["status"], "conflicting_observations")
        self.assertEqual(len(result["review"]["hypotheses"]), 3)
        self.assertIn("Endre bare", self.ask("Hva bør vi teste?")["message"])
        self.assertIn(A, self.ask("Vis kilden")["message"])
        self.assertFalse(self.prompts)

    def test_distinct_period_method_are_not_called_contradiction(self):
        self.ask(A)
        r=self.ask(B)
        comparison=r["review"]["context_comparison"]
        self.assertEqual(comparison["status"],"different_recorded_conditions")
        self.assertEqual(comparison["pairs"][0]["different"],["period","method"])
        self.assertFalse(comparison["contradiction_verified"])
        self.assertIn("ikke nødvendigvis en motsetning",r["message"])
        self.assertNotIn("Kildene er uenige",r["message"])
        self.assertEqual(r["review"]["sources"],[A,B])

    def test_same_labels_unknown_and_mixed_contexts(self):
        self.ask(A)
        r=self.ask("Kilde B (morgen, måling): Prøven er ikke varm.")
        self.assertEqual(r["review"]["context_comparison"]["status"],"same_recorded_conditions")
        self.assertIn("mulig motsetning",r["message"])
        r=self.ask("Kilde C (kveld, måling): Prøven er ikke varm.")
        self.assertEqual(r["review"]["context_comparison"]["status"],"mixed_comparability")
        self.assertEqual(r["review"]["context_comparison"]["counts"]["same_recorded_conditions"],1)
        self.ask("Ny påstand")
        self.ask("Kilde A: Prøven er varm.")
        r=self.ask("Kilde B: Prøven er ikke varm.")
        self.assertEqual(r["review"]["context_comparison"]["status"],"context_unresolved")
        self.assertIn("sammenlignbare",r["message"])
        self.assertFalse(r["review"]["context_comparison"]["context_verified"])

    def test_other_subject_and_property_never_become_counterevidence(self):
        self.ask(A)
        r=self.ask("Kilde C: Vannet er kaldt.")
        self.assertIn("det gjelder «vannet», ikke «prøven»",r["message"])
        self.assertIn("egenskapen er «kaldt», ikke «varm»",r["message"])
        self.assertIn("ikke direkte motbelegg",r["message"])
        self.assertEqual(r["dialogue"]["turns"],[A])
        r=self.ask("Kilde C: Prøven er kald.")
        self.assertIn("egenskapen er «kald», ikke «varm»",r["message"])
        self.assertNotIn("det gjelder",r["message"])
        self.assertEqual(r["dialogue"]["turns"],[A])

    def test_no_majority(self):
        self.ask(A)
        self.ask(B)
        r = self.ask("Kilde C: Prøven er varm.")
        self.assertEqual(r["review"]["status"], "conflicting_observations")
        self.assertFalse(r["truth_verified"])

    def test_duplicate(self):
        self.ask(A)
        self.assertEqual(self.ask(A)["review"]["sources"], [A])

    def test_internal_conflict(self):
        self.ask(A)
        self.assertIn("Samme kilde", self.ask(B.replace("B ", "A "))["message"])

    def test_new_claim(self):
        self.ask(A)
        self.assertIn("annen påstand", self.ask("Kilde C: Vannet er kaldt.")["message"])
        self.ask("Ny påstand")
        self.assertIn("Hvilket emne", self.ask("Hva vet vi?")["message"])

    def test_isolation(self):
        self.ask(A)
        self.state = {}
        self.assertEqual(self.ask(B)["review"]["status"], "reported_challenge")

    def test_memory_confirmation(self):
        self.ask(A)
        result = self.ask("Hva husker du om «koppen»: «farge»?")
        self.assertEqual(result["intent"]["route"], "memory_confirm")
        self.assertFalse(self.prompts)

    def test_draft_separate(self):
        self.ask(A)
        result = self.ask(B, draft=True)
        self.assertEqual(len(self.prompts), 1)
        self.assertIn("ikke varm", self.prompts[0])
        self.assertNotIn("morgen", self.prompts[0])
        self.assertEqual(result["experimental_generation"]["text"], "TESTUTKAST")
        self.assertNotIn("TESTUTKAST", str(result["review"]))
        self.assertNotIn("TESTUTKAST", str(self.ask("Hva vet vi?")))

    def test_bounded(self):
        for i in range(8):
            self.ask(f"Kilde a{i}: Prøven er varm.")
        self.assertIn("Åtte", self.ask(B)["message"])
        self.ask("Hvorfor?", 400, dialogue={"turns":[A]*9})

    def test_invalid_context(self):
        for state in (None, {"turns":[1]}, {"turns":[A],"title":"Bok"},
                      {"turns":[A,"Kilde C: Bilen er ny."]}, {"answer":"forged"}):
            self.ask("Hvorfor?", 400, dialogue=state)

    def test_forged_title(self):
        r = self.ask("Vis kilden", dialogue={"title":"falsk"})
        self.assertFalse(r["evidence"])

    def test_replay_and_refutation(self):
        self.ask(A)
        self.ask(B)
        third = self.ask("Kilde B (morgen, måling): Prøven er varm.")
        self.assertEqual(third["review"]["changes"], [
            {"rule":"kildeopphav", "turn":3, "witnesses":[2,3]}])
        self.assertIn("Observasjon 2 og 3", self.ask("Hva endret seg?")["message"])
        self.assertIn("Endre bare tidsrom", self.ask("Hva bør vi teste?")["message"])

    def test_no_false_refutation(self):
        self.ask(A)
        self.ask(B)
        self.assertIn("Ingen tidligere", self.ask("Hva endret seg?")["message"])

    def test_unlabelled_opposition(self):
        self.ask(A)
        self.ask(B)
        self.ask("Kilde A: Prøven er ikke varm.")
        self.assertIn("mangler kontekst", self.ask("Hva endret seg?")["message"])

    def test_source_paraphrases(self):
        for q in ("Hvilken kilde brukte du?", "Hvor har du det fra?", "Hva er kilden?",
                  "Vis kilden", "Kan du vise kilden?", "Vis meg kilden", "Hvor står det?",
                  "Hva bygger du det på?", "  Kan du   vise meg kildene dine? "):
            with self.subTest(q=q):
                self.ask("Hva er fotosyntese?")
                self.assertEqual(self.ask(q)["evidence"][0]["title"], "Fotosyntese")

    def test_experiment_paraphrases(self):
        self.ask(A)
        self.ask(B)
        for q in ("Hva bør vi teste?", "Hvordan kan vi teste det?", "Hva bør vi undersøke?",
                  "Hva burde vi teste nå?", "Hva gjør vi videre?", "Hva kan vi undersøke?",
                  "Hva kan vi teste?", "Hva er neste steg?"):
            with self.subTest(q=q):
                self.assertIn("Endre bare", self.ask(q)["message"])

    def test_no_partial_followup(self):
        for q in ("Ikke vis kilden", "Vis kilden om Akershus festning", "Hva kan vi teste på Mars?"):
            self.ask("Hva er fotosyntese?")
            self.assertNotIn("Fotosyntese", [e["title"] for e in self.ask(q)["evidence"]])

    def test_authorship_limits(self):
        self.ask("Hva er fotosyntese?")
        r = self.ask("Hvem sier det?")
        self.assertIn("kan ikke bekrefte hvem", r["message"])
        self.assertIsNone(r["answer"])
        self.assertEqual(r["evidence"][0]["title"], "Fotosyntese")

    def test_more_followups(self):
        self.ask("Hva er fotosyntese?")
        for q in ("Har du en kilde?", "Hvor fant du den opplysningen?"):
            self.assertEqual(self.ask(q)["evidence"][0]["title"], "Fotosyntese")
        self.ask(A)
        self.ask(B)
        for q in ("Hva foreslår du?", "Hva blir neste skritt?"):
            self.assertIn("Endre bare", self.ask(q)["message"])

    def exercise(self):
        self.ask("Start personøvelse")
        self.assertEqual(self.state,{"exercise":[]})

    def test_exercise_pair_benchmark(self):
        from academy_norwegian_12 import context_pairs
        rows = list(context_pairs("validation"))
        self.assertEqual(len(rows),1280)
        for i in range(0,len(rows),2):
            self.exercise()
            scene = rows[i][1].splitlines()[0].removeprefix("Bruker: ")
            self.ask(scene)
            initial = self.state
            for skill,prompt,expected in rows[i:i+2]:
                self.state = initial
                query = prompt.splitlines()[2].removeprefix("Bruker: ")
                result = self.ask(query)
                self.assertEqual(result["message"].split(" (")[0],expected,(skill,prompt))
                self.assertFalse(result["canonical_write"] or result["truth_verified"])
                self.assertIn(expected,result["exercise_source"]["quote"])
        self.assertFalse(self.prompts)

    def test_three_turns_and_history(self):
        self.exercise()
        self.ask("Siv (hun) har en nøkkel. Per har et eple.")
        self.ask("Rettelse: Siv har en sykkel i stedet.")
        self.ask("Rettelse: Siv har en lue i stedet.")
        self.assertEqual(self.ask("Hva har hun?")["exercise_source"]["previous"],3)
        self.assertTrue(self.ask("Hva hadde Siv opprinnelig?")["message"].startswith("nøkkel "))
        self.assertTrue(self.ask("Hva har Per?")["message"].startswith("eple "))
        self.assertIn("ikke oppgitt",self.ask("Hva har Ola?")["message"])
        self.ask("Avslutt øvelse")
        self.assertNotIn("exercise",self.state)
        self.exercise()
        self.assertIn("ikke oppgitt",self.ask("Hva har Siv?")["message"])

    def test_independent_fields(self):
        self.exercise()
        self.ask("Oda har en kopp. Oda gjør lekser. Oda mener at skolen er fin.")
        self.ask("Rettelse: Oda mener at skolen er god.")
        for question,expected in (("Hva gjør Oda?","lekser"),("Hva mener Oda?","skolen er god"),
                                  ("Hva mente Oda?","skolen er fin"),("Hva har Oda?","kopp")):
            self.assertTrue(self.ask(question)["message"].startswith(expected+" "))

    def test_ambiguous_and_atomic(self):
        self.exercise()
        self.ask("Lea (hun) har en kopp. Ulla (hun) har en bok.")
        self.assertIn("Hvem mener",self.ask("Hva har hun?")["message"])
        self.assertIn("Hvilken",self.ask("Hvem har den?")["message"])
        saved = self.state
        for bad in ["Lea har et kart.","Rettelse: Pia har et hus.",
                    "Tom har et kart. Lea har en penn.","Lea har ikke en bil.",
                    "Rettelse: Lea (han) har en bok."]:
            self.ask(bad)
            self.assertEqual(self.state,saved)

    def test_exercise_state_validation(self):
        for lines in [None,[1],["A har en bil."],["Per har en penn."]*17]:
            self.ask("Hva har Per?",400,dialogue={"exercise":lines})
        self.ask("Hva har Per?",400,dialogue={"exercise":[],"turns":[]})

    def test_capacity(self):
        self.exercise()
        self.ask("Per har en penn.")
        for i in range(15):
            self.ask("Rettelse: Per har en "+("bil" if i%2 else "katt")+".")
        self.assertEqual(len(self.state["exercise"]),16)
        self.assertIn("Ingen endring",self.ask("Rettelse: Per har en bok.")["message"])
        self.assertTrue(self.ask("Hva har Per?")["message"].startswith("katt "))

    def test_opinion_and_conflict(self):
        self.exercise()
        self.ask("Oda (hun) mener at prøven er varm.")
        self.ask(A)
        self.ask(B)
        item = self.ask("Hva mener hun?",draft=True)
        self.assertEqual(item["comparison"]["status"],"konflikt")
        self.assertEqual(item["review"]["status"],"conflicting_observations")
        self.assertEqual(item["comparison"]["model"],"rejected")
        self.assertNotIn("TESTUTKAST",str(item))
        self.assertEqual(len(self.prompts),1)
        for term in ("oda","prøven","morgen","kveld","måling"):
            self.assertNotIn(term,self.prompts[0].casefold())
        self.assertFalse(item["canonical_write"] or item["truth_verified"])
        self.assertIn("Oda mener",item["message"])

    def test_opinion_history_and_sign(self):
        self.exercise()
        self.ask("Oda mener at prøven er varm. Liv mener at prøven er varm.")
        self.ask(A)
        self.ask("Rettelse: Oda mener at prøven ikke er varm.")
        for q,status in (("Hva mener Oda?","motstand"),("Hva mente Oda?","støtte"),
                         ("Hva mener Liv?","støtte")):
            self.assertEqual(self.ask(q)["comparison"]["status"],status)
        self.assertFalse(self.prompts)

    def test_scoped_observations(self):
        self.exercise()
        self.ask("Ida mener at testen er god.")
        self.ask(A)
        self.ask(B)
        self.assertEqual(self.ask("Hva mener Ida?",draft=True)["comparison"]["matches"],0)
        self.assertFalse(self.prompts)
        self.ask("Kilde C: Testen er god.")
        self.ask("Kilde C: Testen er god.")
        self.ask("Kilde C (morgen, måling): Testen er god.")
        r = self.ask("Hva mener Ida?")
        self.assertEqual(r["comparison"]["supporting"],["c"])
        self.assertEqual(r["comparison"]["matches"],2)
        self.assertNotIn(A,r["review"]["sources"])
        self.ask("Kilde C: Testen er ikke god.")
        self.assertIn("Samme kilde",self.ask("Hva mener Ida?")["message"])
        self.exercise()
        self.assertNotIn("observations",self.state)

    def test_bad_observations(self):
        for bad in ([A,A],[1],None,[A]*9,["Ada har en penn."]):
            self.ask("Hva mener Ida?",400,dialogue={"exercise":[],"observations":bad})

    def test_model_check(self):
        from academy_dialogue import _model_check
        def check(text):
            return _model_check(True,False,"støtte",
                lambda p:dict(valid_utf8=True,continuation=text),lambda p:True)
        self.assertEqual(check("Støtte."),"matched")
        for text in ("Støtte. Ekstra tekst","",None,"motstand"):
            self.assertNotEqual(check(text),"matched")
        self.assertEqual(_model_check(True,False,"støtte",lambda p:1/0,lambda p:True),"unavailable")

    def test_original_free_examples(self):
        from academy_teacher_13 import free_probes
        for _,prompt,label in free_probes():
            text = prompt.removesuffix(" Vurder:")
            result = self.ask("Vurder tekst: "+text)
            self.assertEqual(result["paragraph"]["status"],label,text)
            self.assertFalse(result["truth_verified"] or result["canonical_write"])
            self.assertFalse(result["evidence"])
            for part in result["paragraph"]["parts"]:
                self.assertEqual(text[part["start"]:part["end"]],part["quote"])

    def test_paragraph_contrasts(self):
        examples = {
            "Vakten sier at døra er låst.":"uavklart",
            "Nora tror at den er åpen, men Liv sier at den er stengt.":"motstand",
            "Jon sier nei, men Ada sier ja.":"konflikt",
            "Jon sier ja. Jon sier nei.":"konflikt",
            "Vakten avviser alle ved inngangen.":"motstand",
            "Nora fikk ikke gå inn.":"uavklart",
            "Eieren sier at den ikke er stengt.":"støtte",
            "Liv sier at den ikke er åpen.":"motstand",
            "Per sier at den var åpen i går.":"uavklart",
            "Ingen vet om den er stengt.":"uavklart",
            "Nora tror ikke at den er stengt.":"uavklart",
            "Lea sier at den er åpen. Det er uklart hva vakten sa.":"uavklart",
            "Vakten sier at kafeen er stengt.":"uavklart",
            "Vakten sier at hallen er åpen. Kafeen er stengt.":"støtte",
            "Ada skriver at publikum ikke får komme inn.":"motstand",
            "Emil sier at publikum får komme inn.":"støtte",
        }
        for body,expected in examples.items():
            r=self.ask("Vurder tekst: Er hallen åpen? "+body)
            self.assertEqual(r["paragraph"]["status"],expected,body)

    def test_paragraph_preserves_observations(self):
        self.ask(A)
        saved=self.state
        r=self.ask("Vurder tekst: Er kafeen stengt? Liv sier at den er åpen.",draft=True)
        self.assertEqual(self.state,saved)
        self.assertEqual(r["paragraph"]["parts"][0]["speaker"],"Liv")
        self.assertEqual(r["paragraph"]["status"],"motstand")
        self.assertFalse(self.prompts)
        self.assertEqual(self.ask(B)["review"]["status"],"conflicting_observations")

    def test_paragraph_limit(self):
        for text in ("", "Er hallen åpen? "+"Liv sier ja. "*13, "Er hallen åpen?","Når åpner hallen?"):
            r=self.ask("Vurder tekst: "+text)
            self.assertEqual(r["paragraph"]["status"],"uavklart")

    def test_paragraph_matrix(self):
        from academy_paragraph_133 import assess_text
        from itertools import product
        for place in ("hallen","butikken","parken","klubben","kinoen","kafeen"):
            for wanted,actual,source in product(("åpen","stengt"),("åpen","stengt"),("Nora","Emil")):
                for verb in ("sier","skriver","bekrefter","tror","gjetter","antar","mener"):
                    text=f"Er {place} {wanted}? {source} {verb} at {place} er {actual}."
                    assessment,_=assess_text(text)
                    expected="støtte" if wanted==actual else "motstand"
                    if verb in ("tror","gjetter","antar","mener"):
                        expected="uavklart"
                    self.assertEqual(assessment["status"],expected,text)
                    self.assertEqual(assessment["parts"][0]["speaker"],source)

    def test_paragraph_ambiguous_reference(self):
        r=self.ask("Vurder tekst: Er hallen åpen? Kafeen er stengt. Liv sier at den er åpen.")
        self.assertEqual(r["paragraph"]["status"],"uavklart")
        self.assertIn("flere steder",r["message"])

    def test_reports_joined_by_og(self):
        from academy_teacher_13 import VENUES
        for place in VENUES:
            for join in (" og ",", og "):
                for first,second,status in (("sier","skriver","konflikt"),
                                            ("tror","sier","motstand"),
                                            ("bekrefter","antar","støtte"),
                                            ("gjetter","mener","uavklart")):
                    q=f"Er {place} åpen? Liv {first} at {place} er åpen{join}Åse {second} at {place} er stengt."
                    r=self.ask("Vurder tekst: "+q)["paragraph"]
                    self.assertEqual(r["status"],status,q)
                    self.assertEqual([part["speaker"] for part in r["parts"]],["Liv","Åse"])
                    for part in r["parts"]:
                        self.assertEqual(q[part["start"]:part["end"]],part["quote"])

    def test_implicit_access_with_two_venues(self):
        for report in ("Vakten slipper alle inn","Jeg fikk gå inn","Per sier ja",
                       "Vakten avviser alle ved inngangen","Publikum får ikke komme inn"):
            q="Er hallen åpen? Kafeen er stengt. "+report+"."
            r=self.ask("Vurder tekst: "+q)
            self.assertEqual(r["paragraph"]["status"],"uavklart",q)
            self.assertEqual(r["paragraph"]["parts"][-1]["kind"],"ukjent")
            self.assertIn("Hvilket sted",r["message"])

    def test_independent_access_and_time(self):
        for body,status in (("Kafeen er stengt. Publikum får komme inn i hallen.","støtte"),
                            ("I går var hallen åpen og Liv sier at hallen er stengt.","motstand"),
                            ("Hun fikk kjøpe billett og gå inn.","støtte")):
            r=self.ask("Vurder tekst: Er hallen åpen? "+body)
            self.assertEqual(r["paragraph"]["status"],status,body)

    def test_now_against_prior_status(self):
        for place in ("hallen","butikken","parken","klubben","kinoen","kafeen"):
            for old,current in (("stengt","åpen"),("åpen","stengt")):
                for time in ("nå","i dag","akkurat nå"):
                    q=f"Er {place} {current}? I går var {place} {old}, men {time} er {place} {current}."
                    result=self.ask("Vurder tekst: "+q)["paragraph"]
                    self.assertEqual(result["status"],"støtte",q)
                    self.assertEqual(result["parts"][0]["kind"],"tid")
                    self.assertEqual(result["parts"][1]["kind"],current)

    def test_coordinated_attribution(self):
        for join in (" og ",", men "," og at "):
            for verb in ("sier","tror"):
                body=f"Liv {verb} at hallen er åpen{join}kafeen er stengt."
                for place,expected in (("hallen","støtte"),("kafeen","motstand")):
                    q=f"Er {place} åpen? "+body
                    r=self.ask("Vurder tekst: "+q)["paragraph"]
                    self.assertEqual(r["status"],expected if verb=="sier" else "uavklart",q)
                    self.assertEqual([p["speaker"] for p in r["parts"]],["Liv","Liv"])
                    for part in r["parts"]:
                        self.assertEqual(part["quote"],q[part["start"]:part["end"]])

    def test_uncertain_other_place_and_new_speaker(self):
        for body in ("I går var kafeen åpen. Den er stengt.",
                     "Liv tror at kafeen er åpen. Den er stengt."):
            r=self.ask("Vurder tekst: Er hallen åpen? "+body)
            self.assertEqual(r["paragraph"]["status"],"uavklart")
        r=self.ask("Vurder tekst: Er hallen åpen? Liv tror at den er stengt, men Per sier at den er åpen.")
        self.assertEqual(r["paragraph"]["status"],"støtte")
        self.assertEqual(r["paragraph"]["parts"][1]["speaker"],"Per")

    def test_why_contrasts(self):
        from academy_teacher_13 import VENUES
        from academy_causality_135 import EVENTS
        from academy_paragraph_133 import assess_text
        for place in VENUES:
            for event,clause in EVENTS.items():
                for body,status in (
                    (f"{place} stengte etter {event}","rekkefølge"),
                    (f"Etter {event} stengte {place}","rekkefølge"),
                    (f"{place} stengte etter at {clause}","rekkefølge"),
                    (f"{place} stengte fordi {clause}","påstand"),
                    (f"Liv tror at {place} stengte fordi {clause}","hypotese"),
                    (f"Stengingen av {place} kan skyldes {event}","hypotese"),
                    (f"Driftsloggen oppgir at {place} stengte på grunn av {event}","dokumenthenvisning"),
                    (f"Stengingen av {place} skyldtes ikke {event}","uavklart")):
                    text=f"Hvorfor stengte {place}? {body}."
                    r,_=assess_text(text)
                    self.assertEqual(r["status"],status,text)
                    self.assertFalse(r["verified"])
                    self.assertEqual(r["parts"][0]["event"],event)

    def test_why_http(self):
        text=("Hvorfor stengte hallen? Rapporten oppgir at hallen stengte fordi strømmen gikk. "
              "  Liv sier at stengingen av hallen ikke skyldtes strømbruddet.")
        r=self.ask("Vurder tekst: "+text)
        self.assertEqual(r["paragraph"]["status"],"konflikt")
        self.assertEqual([p["speaker"] for p in r["paragraph"]["parts"]],["Rapporten","Liv"])
        for part in r["paragraph"]["parts"]:
            self.assertEqual(text[part["start"]:part["end"]],part["quote"])

    def test_why_boundaries(self):
        for body,status in (
            ("Kafeen stengte på grunn av strømbruddet.","uavklart"),
            ("Hallen stengte ikke fordi strømmen gikk.","uavklart"),
            ("Ingen sier at hallen stengte fordi strømmen gikk.","uavklart"),
            ("Hallen stengte etter strømbruddet. Rapporten oppgir at hallen kanskje stengte på grunn av strømbruddet.","hypotese"),
            ("Hallen stengte etter strømbruddet. Liv sier at hallen stengte fordi brannalarmen gikk.","påstand"),
            ("Hallen stengte etter strømbruddet. Det er uklart.","uavklart"),
            ("Hallen stengte etter strømbruddet. "*13,"uavklart")):
            r=self.ask("Vurder tekst: Hvorfor stengte hallen? "+body)
            self.assertEqual(r["paragraph"]["status"],status,body)

    def test_competing_explanations_matrix(self):
        from itertools import permutations
        from academy_causality_135 import EVENTS
        from academy_teacher_13 import VENUES
        from academy_paragraph_133 import assess_text
        for place in VENUES:
            for a,b in permutations(EVENTS,2):
                report=f"Rapporten oppgir at {place} stengte på grunn av {a}."
                guess=f"Liv tror at {place} stengte på grunn av {b}."
                for body in (report+" "+guess,guess+" "+report):
                    text=f"Hvorfor stengte {place}? "+body
                    r,msg=assess_text(text)
                    self.assertEqual(r["status"],"flere forklaringer",text)
                    rows={x["event"]:x for x in r["explanations"]}
                    self.assertEqual(set(rows),{a,b})
                    self.assertEqual(rows[a]["status"],"dokumenthenvisning")
                    self.assertEqual(rows[b]["status"],"hypotese")
                    self.assertNotEqual(rows[a]["question"],rows[b]["question"])
                    for event,row in rows.items():
                        self.assertIn(row["question"],msg)
                        self.assertIn(event,msg.casefold())
                        self.assertEqual([r["parts"][i]["event"] for i in row["part_indices"]],[event])
                    self.assertFalse(r["verified"])

    def test_comparison_scope(self):
        base="Liv tror at hallen stengte fordi strømmen gikk. "
        for extra,status,count in (
            (base,"hypotese",1),
            ("Kafeen stengte fordi brannalarmen gikk.","hypotese",1),
            ("Hallen stengte etter brannalarmen.","hypotese",1),
            ("Stengingen av hallen skyldtes ikke strømbruddet.","uavklart",1),
            ("Stengingen av hallen skyldtes ikke brannalarmen.","hypotese",2),
            ("Hallen stengte fordi brannalarmen gikk. Noe er uklart.","uavklart",2),
            ("Hallen stengte fordi brannalarmen gikk. Stengingen av hallen skyldtes ikke brannalarmen.","konflikt",2)):
            r=self.ask("Vurder tekst: Hvorfor stengte hallen? "+base+extra)
            self.assertEqual(r["paragraph"]["status"],status,extra)
            self.assertEqual(len(r["paragraph"]["explanations"]),count)
            self.assertFalse(r["truth_verified"])
            self.assertFalse(r["canonical_write"])
            self.assertIn("strømbruddet",r["message"].casefold())

    def test_duplicate_and_conflict_sources(self):
        report="Hallen stengte på grunn av oppussingen. "
        body=report*2+"Stengingen av hallen skyldtes ikke oppussingen. Stengingen av hallen kan skyldes vannlekkasjen."
        r=self.ask("Vurder tekst: Hvorfor stengte hallen? "+body)
        a,b=r["paragraph"]["explanations"]
        self.assertEqual(a["part_indices"],[0,1,2])
        self.assertEqual(a["status"],"konflikt")
        self.assertEqual(b["status"],"hypotese")
        self.assertIn("vannlekkasjen",r["message"].casefold())

    def test_revision_chain(self):
        from academy_teacher_13 import VENUES
        from academy_causality_135 import EVENTS
        from academy_paragraph_133 import assess_text
        for place in VENUES:
            for event,clause in EVENTS.items():
                body=f"{place} stengte fordi {clause}."
                text=(f"Hvorfor stengte {place}? Liv tror at {body} "
                      f"Rapporten oppgir at {body} Rapporten oppgir at {body} "
                      f"Stengingen av {place} skyldtes ikke {event}.")
                r,msg=assess_text(text)
                steps=r["revisions"]
                self.assertEqual([s["after"] for s in steps],
                                 ["hypotese","dokumenthenvisning","dokumenthenvisning","konflikt"])
                self.assertEqual([s["changed"] for s in steps],[True,True,False,True])
                self.assertEqual(steps[-1]["overall"],r["status"])
                self.assertNotIn("Utsagn 3",msg)
                self.assertIn("Utsagn 4",msg)
                for step in steps:
                    p=r["parts"][step["part_index"]]
                    self.assertEqual(p["quote"],text[p["start"]:p["end"]])

    def test_revision_scope_http(self):
        r=self.ask("Vurder tekst: Hvorfor stengte hallen? Hallen stengte etter strømbruddet. "
                   "Liv tror at hallen stengte fordi strømmen gikk. Kafeen stengte fordi strømmen gikk. "
                   "Hallen stengte fordi brannalarmen gikk. Stengingen av hallen skyldtes ikke strømbruddet.")
        steps=r["paragraph"]["revisions"]
        self.assertEqual([s["changed"] for s in steps],[False,True,False,True,True])
        self.assertEqual(steps[-1]["before"],"hypotese")
        self.assertEqual(steps[-1]["after"],"omstridt hypotese")
        self.assertFalse(r["canonical_write"])
        self.assertFalse(r["truth_verified"])

    def test_cause_continuation(self):
        from academy_teacher_13 import VENUES
        from academy_causality_135 import EVENTS
        for venue in VENUES:
            for event,clause in EVENTS.items():
                self.ask(f"Vurder tekst: Hvorfor stengte {venue}? Liv tror at {venue} stengte fordi {clause}")
                update=f"Ny opplysning: Rapporten oppgir at {venue} stengte på grunn av {event}."
                r=self.ask(update)["paragraph"]
                self.assertEqual(r["update"],dict(previous="hypotese",first_new_index=1))
                self.assertEqual(r["status"],"dokumenthenvisning")
                self.assertFalse(self.ask(update)["paragraph"]["revisions"][-1]["changed"])
                r=self.ask(f"Ny opplysning: Stengingen av {venue} skyldtes ikke {event}.")
                self.assertEqual(r["paragraph"]["status"],"konflikt")
                self.assertEqual(len(r["paragraph"]["parts"]),4)
                self.assertFalse(r["canonical_write"])
                self.assertFalse(r["truth_verified"])

    def test_cause_reset_and_scope(self):
        self.ask(A)
        original=self.state
        self.ask("Vurder tekst: Hvorfor stengte hallen? Hallen stengte fordi strømmen gikk.")
        saved=self.state
        for body in ("Kafeen stengte etter strømbruddet.","Uklart.","","Hallen stengte etter strømbruddet. "*12):
            self.ask("Ny opplysning: "+body)
            self.assertEqual(self.state,saved)
        self.ask("Avslutt årsakssak")
        self.assertEqual(self.state,original)
        self.assertNotIn("paragraph",self.ask("Ny opplysning: Hallen stengte fordi strømmen gikk."))
        self.assertEqual(self.ask(B)["review"]["status"],"conflicting_observations")

    def test_cause_replacement(self):
        self.ask("Vurder tekst: Hvorfor stengte hallen? Hallen stengte fordi strømmen gikk.")
        self.ask("Vurder tekst: Hvorfor stengte parken? Parken stengte etter brannalarmen.")
        r=self.ask("Ny opplysning: Parken stengte fordi brannalarmen gikk.")
        self.assertEqual(len(r["paragraph"]["parts"]),2)
        self.assertNotIn("hallen",self.state["cause_text"])
        self.ask("Nytt tema")
        self.assertNotIn("cause_text",self.state)

    def test_invalid_cause_history(self):
        for forged in (None,{"status":"konflikt"},"Er hallen åpen? Liv sier ja.","x"*1601):
            self.state={"cause_text":forged}
            self.ask("Ny opplysning: Hallen stengte etter strømbruddet.",expected=400)

    def test_six_cases(self):
        from academy_teacher_13 import VENUES
        for place in VENUES:
            self.ask(f"Vurder tekst: Hvorfor stengte {place}? Liv tror at {place} stengte fordi strømmen gikk.")
        self.assertEqual(len(self.state["parked"]),5)
        for place in VENUES:
            self.assertIn(place.capitalize(),self.ask("Vis saker")["message"])
            r=self.ask("Bytt sak: "+place)
            self.assertEqual(r["paragraph"]["status"],"hypotese")
            saved=self.state["parked"]
            r=self.ask(f"Ny opplysning: Stengingen av {place} skyldtes ikke strømbruddet.")
            self.assertEqual(self.state["parked"],saved)
            self.assertEqual(r["paragraph"]["explanations"][0]["status"],"omstridt hypotese")
        for place in reversed(VENUES):
            r=self.ask("Bytt sak: "+place)
            self.assertEqual(r["paragraph"]["venue"],place)
            self.assertEqual(len(r["paragraph"]["parts"]),2)
            self.ask("Avslutt årsakssak")
        self.assertEqual(self.ask("Vis saker")["message"],"Ingen åpne saker.")

    def test_case_guards(self):
        for place in ("hallen","parken"):
            self.ask(f"Vurder tekst: Hvorfor stengte {place}? {place} stengte etter brannalarmen.")
        saved=self.state
        for cmd in ("Bytt sak: kinoen","Ny opplysning: Hallen stengte fordi strømmen gikk.",
                    "Vurder tekst: Hvorfor stengte hallen? Hallen stengte fordi strømmen gikk."):
            self.ask(cmd)
            self.assertEqual(self.state,saved)
        self.ask("Nytt tema")
        self.assertNotIn("parked",self.state)
        self.assertNotIn("cause_text",self.state)

    def test_case_validation(self):
        hall="Hvorfor stengte hallen? Hallen stengte etter strømbruddet."
        for cases in ([],{"parken":hall},{"hallen":hall},{"parken":None}):
            self.state={"cause_text":hall,"parked":cases}
            self.ask("Vis saker",expected=400)
