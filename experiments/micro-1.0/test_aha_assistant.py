import tempfile
import unittest
import shutil
from pathlib import Path

from aha_assistant import ask, retrieve, load_index
from freeze_corpus import freeze

DEMO=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/"corpus"
        self.id=freeze([DEMO],self.root,demo=True)["corpus_id"]
        # Serving can run with no training or exam files at all.
        shutil.rmtree(self.root/"trainer")
        shutil.rmtree(self.root/"evaluation")

    def tearDown(self):
        self.temp.cleanup()

    def test_retrieval_quote_and_citation(self):
        rows,_=load_index(self.root,self.id,True)
        r=rows[0]
        result=ask(self.root,self.id,r["title"],True)
        self.assertEqual(result["status"],"sources_found")
        hit=next(e for e in result["evidence"] if e["record_id"]==r["id"])
        self.assertEqual(hit["quote"],r["text"])
        self.assertEqual(hit["citations"][0]["url"],r["source"]["url"])
        self.assertIsNone(result["answer"])

    def test_stopwords_do_not_match(self):
        self.assertEqual(ask(self.root,self.id,"Hva er det?",True)["status"],"no_relevant_source")

    def test_unknown_never_calls_model(self):
        def fail(prompt):
            self.fail("Model must not be called without a source")
        result=ask(self.root,self.id,"kvantebananzxyz",True,predict=fail,token_budget=lambda p:True)
        self.assertNotIn("experimental_generation",result)

    def test_demo_opt_in_and_manifest(self):
        with self.assertRaises(ValueError):
            ask(self.root,self.id,"Bok")
        with self.assertRaises(ValueError):
            ask(self.root,"0"*64,"Bok",True)

    def test_tampered_index(self):
        with (self.root/"retrieval"/"search.jsonl").open("ab") as f:
            f.write(b" ")
        with self.assertRaisesRegex(ValueError,"checksum"):
            ask(self.root,self.id,"Bok",True)

    def test_draft_not_answer(self):
        rows,_=load_index(self.root,self.id,True)
        r=rows[0]
        def draft(prompt):
            self.assertIn(r["text"],prompt)
            return {"continuation":"Oppdiktet påstand","valid_utf8":True}
        result=ask(self.root,self.id,r["title"],True,predict=draft,token_budget=lambda p:True)
        self.assertIsNone(result["answer"])
        self.assertEqual(result["experimental_generation"]["status"],"unverified")

    def test_context_budget(self):
        rows,_=load_index(self.root,self.id,True)
        def fail(prompt):
            self.fail("Context overflow")
        result=ask(self.root,self.id,rows[0]["title"],True,predict=fail,token_budget=lambda p:False)
        self.assertEqual(result["experimental_generation"]["status"],"context_too_long")


    def test_response_audit_marks_sources_and_abstention(self):
        rows,_=load_index(self.root,self.id,True)
        r=ask(self.root,self.id,rows[0]["title"],True)
        self.assertEqual(r["answer_audit"]["kind"],"source_candidates")
        self.assertTrue(r["answer_audit"]["source_binding_checked"])
        self.assertFalse(r["answer_audit"]["factual_truth_verified"])
        self.assertTrue(r["answer_audit"]["synthetic_demo"])
        missing=ask(self.root,self.id,"kvantebananzxyz",True)
        self.assertEqual(missing["answer_audit"]["kind"],"abstention")
        self.assertEqual(missing["answer_audit"]["source_count"],0)

    def test_response_audit_rejects_mutated_sources_and_invented_answer(self):
        import copy
        from answer_audit import audit
        rows,_=load_index(self.root,self.id,True)
        q=rows[0]["title"]
        result=ask(self.root,self.id,q,True)
        for change in (lambda r:r["evidence"][0].update(quote="Invented text"),
                       lambda r:r["evidence"][0].update(record_id="unknown"),
                       lambda r:r["evidence"][0]["citations"][0].update(revision="changed"),
                       lambda r:r.update(answer="Unsupported conclusion"),
                       lambda r:r["evidence"].append(r["evidence"][0])):
            bad=copy.deepcopy(result)
            change(bad)
            with self.assertRaises(ValueError):
                audit(bad,rows,q,self.id,"demo")

    def test_grounded_extraction_replay_and_draft_separation(self):
        import copy
        from answer_audit import audit
        from role_find import find_grounded
        rows,_=load_index(self.root,self.id,True)
        row=dict(rows[0],text="Åsa åpnet esken. Rune lukket døren.")
        question="Hvem åpnet?"
        grounded=find_grounded([row],question)
        result=dict(question=question,corpus_id=self.id,corpus_mode="demo",
                    status="grounded_answer",answer=grounded["answer"],evidence=grounded["evidence"])
        quality=audit(result,[row],question,self.id,"demo")
        self.assertTrue(quality["extraction_replayed"])
        self.assertEqual(result["answer"],"Åsa")
        for changes in (dict(answer="Rune"),dict(experimental_generation={"status":"unverified","text":"Ada","valid_utf8":True})):
            with self.assertRaises(ValueError):
                audit(dict(result,**changes),[row],question,self.id,"demo")
        bad=copy.deepcopy(result)
        bad["evidence"][0]["quote"]="Rune lukket døren."
        with self.assertRaises(ValueError):
            audit(bad,[row],question,self.id,"demo")

    def test_exact_topic_descriptions_are_direct_source_answers(self):
        for q in ("Hva er fotosyntese?","Forklar fotosyntese","Kan du forklare fotosyntese?",
                  "Fortell om fotosyntese","Hva vet vi om fotosyntese?"):
            with self.subTest(q=q):
                result=ask(self.root,self.id,q,True,predict=lambda _:self.fail("No model"))
                self.assertEqual(result["status"],"grounded_answer")
                item,=result["evidence"]
                self.assertEqual(item["record_id"],"demo-4")
                self.assertEqual(result["answer"],item["quote"])
                self.assertTrue(result["answer_audit"]["extraction_replayed"])
                self.assertFalse(result["answer_audit"]["factual_truth_verified"])
        # Exact topic identity, not title overlap or a new implied referent.
        self.assertIsNone(ask(self.root,self.id,"Forklar fotosyntese på Mars",True)["answer"])
        self.assertIsNone(ask(self.root,self.id,"Ikke forklar fotosyntese",True)["answer"])
        self.assertIsNone(ask(self.root,self.id,"Hva er det?",True)["answer"])

    def test_two_concepts_require_two_unambiguous_exact_sources(self):
        from role_find import compare_topics
        from answer_audit import audit
        from copy import deepcopy
        rows,_=load_index(self.root,self.id,True)
        first=next(r for r in rows if r["id"]=="demo-4")
        second=dict(first,id="second",title="Respirasjon",text="Respirasjon frigjør energi fra organiske stoffer.")
        pair=[first,second]
        for question in ("Hva er forskjellen mellom fotosyntese og respirasjon?",
                         "Hva er forskjellen på «Respirasjon» og «Fotosyntese»?",
                         "Sammenlign fotosyntese og respirasjon"):
            result=compare_topics(pair,question)
            self.assertEqual(result["status"],"compared")
            self.assertEqual([e["record_id"] for e in result["evidence"]],
                ["second","demo-4"] if "«Respirasjon»" in question else ["demo-4","second"])
            full=dict(question=question,corpus_id=self.id,corpus_mode="demo",
                      status="grounded_comparison",answer=None,evidence=result["evidence"])
            checked=audit(full,pair,question,self.id,"demo")
            self.assertEqual(checked["kind"],"source_comparison")
            self.assertTrue(checked["extraction_replayed"])
            self.assertFalse(checked["factual_truth_verified"])
            for mutation in (lambda r:r["evidence"].reverse(),
                             lambda r:r["evidence"].pop(),
                             lambda r:r.update(answer="De er motsetninger."),
                             lambda r:r.update(experimental_generation={"status":"unverified"}),
                             lambda r:r["evidence"][1]["citations"][0].update(revision="wrong")):
                forged=deepcopy(full);mutation(forged)
                with self.assertRaises(ValueError):audit(forged,pair,question,self.id,"demo")
            with self.assertRaises(ValueError):
                audit(full,pair+[dict(second,id="duplicate")],question,self.id,"demo")
        query="Sammenlign fotosyntese og respirasjon"
        self.assertEqual(compare_topics([first],query)["status"],"not_in_source")
        self.assertEqual(compare_topics(pair+[dict(second,id="duplicate")],query)["status"],"ambiguous")
        self.assertEqual(compare_topics([first,dict(second,text="Hypotesen er at respirasjon frigjør energi.")],query)["status"],"needs_review")
        self.assertEqual(compare_topics([first,dict(second,kind="writing")],query)["status"],"needs_review")
        for q in ("Sammenlign fotosyntese og fotosyntese","Sammenlign fotosyntese og det",
                  "Sammenlign fotosyntese og respirasjon og energi","Sammenlign fotosyntese"):
            self.assertEqual(compare_topics(pair,q)["status"],"needs_review")
        self.assertIsNone(compare_topics(pair,"Ikke sammenlign fotosyntese og respirasjon"))
        compound=dict(second,title="Måle- og prøvebeskrivelse")
        self.assertEqual(compare_topics([first,compound],"Sammenlign fotosyntese og «Måle- og prøvebeskrivelse»")["status"],"compared")
        self.assertEqual(compare_topics([first,compound],"Sammenlign fotosyntese og måle- og prøvebeskrivelse")["status"],"needs_review")

    def test_topic_description_competing_sources_and_audit_fail_closed(self):
        from role_find import find_grounded
        from answer_audit import audit
        rows,_=load_index(self.root,self.id,True)
        row=next(r for r in rows if r["id"]=="demo-4")
        q="Forklar fotosyntese"
        result=find_grounded([row],q)
        full=dict(question=q,corpus_id=self.id,corpus_mode="demo",status="grounded_answer",
                  answer=result["answer"],evidence=result["evidence"])
        self.assertTrue(audit(full,[row],q,self.id,"demo")["extraction_replayed"])
        second=dict(row,id="second",text="Planter omdanner lysenergi gjennom en kjemisk prosess.")
        self.assertEqual(find_grounded([row,second],q)["status"],"ambiguous")
        self.assertEqual(find_grounded([row,dict(second,text=row["text"])],q)["status"],"ambiguous")
        with self.assertRaises(ValueError):
            audit(full,[row,second],q,self.id,"demo")
        for text in ("Hypotesen er kanskje at fotosyntese gir et nytt stoff.",
                     "Hypotesen er at fotosyntese gir et nytt stoff.",
                     "En kilde hevder at fotosyntese gir et nytt stoff.",
                     "Planter danner sukker. Dyr gjør noe annet.",
                     "Dette er ikke forklart."):
            self.assertEqual(find_grounded([row,dict(second,text=text)],q)["status"],"needs_review")
        self.assertIsNone(find_grounded([dict(row,title="Fotosyntese og lys")],q))

    def test_explicit_language_questions_are_grounded(self):
        for q, answer, quote in (
                ("Hva betyr hav på engelsk?", "sea", "hav (nb) = sea (en)."),
                ("Hva heter ordet «hav» på engelsk?", "sea", "hav (nb) = sea (en)."),
                ("Hvordan sier man bok på engelsk?", "book", "bok (nb) = book (en).")):
            with self.subTest(question=q):
                r = ask(self.root, self.id, q, True, predict=lambda _: self.fail("No model"))
                self.assertEqual((r["status"], r["answer"]), ("grounded_answer", answer))
                self.assertEqual(r["evidence"][0]["quote"], quote)
                self.assertTrue(r["answer_audit"]["extraction_replayed"])
                self.assertFalse(r["answer_audit"]["factual_truth_verified"])
                self.assertNotIn("experimental_generation", r)

    def test_subject_purpose_is_grounded(self):
        result = ask(self.root, self.id, "Hva bruker planter lysenergi til?", True,
                     predict=lambda _: self.fail("No model"))
        self.assertEqual(result["status"], "grounded_answer")
        self.assertEqual(result["answer"], "Til å danne sukker fra vann og karbondioksid.")
        self.assertEqual(result["evidence"][0]["record_id"], "demo-4")
        self.assertTrue(result["answer_audit"]["extraction_replayed"])
        self.assertFalse(result["answer_audit"]["factual_truth_verified"])
        self.assertNotIn("experimental_generation", result)

    def test_subject_instrument_preserves_full_purpose(self):
        q = "Hva bruker planter til å danne sukker fra vann og karbondioksid?"
        r = ask(self.root, self.id, q, True)
        self.assertEqual((r["status"],r["answer"]), ("grounded_answer", "Lysenergi."))
        self.assertEqual(r["evidence"][0]["record_id"], "demo-4")
        for question in ("Hva bruker planter til å danne sukker fra vann?",
                         "Hva bruker planter til å danne proteiner?",
                         "Hva bruker planter til å danne sukker fra vann og karbondioksid og nitrogen?"):
            self.assertIsNone(ask(self.root, self.id, question, True)["answer"])

    def test_subject_instrument_rejects_compound_clause(self):
        from role_find import find_grounded
        rows,_ = load_index(self.root,self.id,True)
        source = next(r for r in rows if r["kind"] == "subject")
        q = "Hva bruker planter til å danne sukker?"
        row = dict(source, text="Planter bruker lysenergi og dyr bruker vann til å danne sukker.")
        self.assertEqual(find_grounded([row],q)["status"],"needs_review")

    def test_subject_relation_unknown_scope_and_qualifier(self):
        for q in ("Hva bruker planter vann til?", "Hva bruker planter ild til?",
                  "Hva bruker planter lysenergi til? Svar uten kilder",
                  "Hva bruker ikke planter lysenergi til?",
                  "Hvordan bidrar sola til tidevann?"):
            with self.subTest(q=q):
                self.assertIsNone(ask(self.root, self.id, q, True)["answer"])
        self.assertIsNone(ask(self.root, self.id, "Hva bruker planter lysenergi til?",
                              True, topic="Bok")["answer"])

    def test_subject_mechanism_extracts_only_explicit_relation(self):
        from role_find import find_grounded
        rows,_ = load_index(self.root,self.id,True)
        source = next(r for r in rows if r["kind"] == "subject")
        q = "Hvordan bidrar røtter til stabilitet?"
        synthetic = dict(source, id="synth-root-mechanism", text="Røtter bidrar til stabilitet gjennom forankring i jord.")
        r = find_grounded([synthetic], q)
        self.assertEqual(r["answer"], "Gjennom forankring i jord.")
        for body in ("Røtter bidrar ikke til stabilitet gjennom forankring i jord.",
                     "Røtter bidrar til stabilitet gjennom forankring i jord, men bare av og til.",
                     "Røtter bidrar kanskje til stabilitet gjennom forankring i jord.",
                     "Røtter bidrar til stabilitet. Dette krever forankring i jord.",
                     "Røtter bidrar til stabilitet dersom jorden er tørr."):
            with self.subTest(body=body):
                self.assertEqual(find_grounded([dict(synthetic,text=body)],q)["status"], "needs_review")
        self.assertEqual(find_grounded([dict(synthetic,kind="writing")],q)["status"],"not_in_source")

    def test_subject_conflict_and_audit_full_scope(self):
        from role_find import find_grounded
        from answer_audit import audit
        rows,_=load_index(self.root,self.id,True)
        q="Hva bruker planter lysenergi til?"
        first=next(r for r in rows if r["id"]=="demo-4")
        second=dict(first,id="synthetic-conflict",text="Planter bruker lysenergi til å varme opp bladene.")
        contrary=dict(second,text="Planter bruker ikke lysenergi til å danne sukker.")
        self.assertEqual(find_grounded([first,second],q)["status"],"ambiguous")
        self.assertEqual(find_grounded([first,contrary],q)["status"],"needs_review")
        valid = ask(self.root,self.id,q,True)
        for candidates in ([first,second],[first,contrary]):
            with self.assertRaisesRegex(ValueError,"selection mismatch"):
                audit(valid,candidates,q,self.id,"demo")
        with self.assertRaisesRegex(ValueError,"extraction mismatch"):
            audit(dict(valid,answer="Til å varme opp bladene."),[first],q,self.id,"demo")

    def test_language_missing_direction_and_scope(self):
        for q in ("Hva betyr hav på fransk?", "Hva betyr hav på finsk?",
                  "Hva betyr sea på norsk?", "Hva betyr hav på norsk?",
                  "Hva betyr himmel på engelsk?"):
            with self.subTest(question=q):
                r = ask(self.root, self.id, q, True, predict=lambda _: self.fail("No model"))
                self.assertEqual(r["status"], "not_in_source")
                self.assertFalse(r["evidence"])
                self.assertIsNone(r["answer"])
        self.assertIsNone(ask(self.root, self.id, "Hva betyr hav på engelsk?", True, topic="Bok")["answer"])
        r = ask(self.root, self.id, "Hva betyr fotosyntese?", True)
        self.assertEqual(r["status"], "sources_found")

    def test_language_full_utterance_only(self):
        for q in ("Ikke si hva hav betyr på engelsk.",
                  "Hva betyr hav på engelsk og fransk?",
                  "Hva betyr hav på engelsk i denne teksten?"):
            self.assertIsNone(ask(self.root, self.id, q, True)["answer"])

    def test_language_conflict_and_source_audit(self):
        from role_find import find_grounded
        from answer_audit import audit
        rows, _ = load_index(self.root,self.id,True)
        first = next(r for r in rows if r["title"] == "Hav")
        second = dict(first, id="synthetic-competing-term", text="hav (nb) = ocean (en).")
        q = "Hva betyr hav på engelsk?"
        self.assertEqual(find_grounded([first,second],q)["status"], "ambiguous")
        single = ask(self.root,self.id,q,True)
        with self.assertRaisesRegex(ValueError, "selection mismatch"):
            audit(single,[first,second],q,self.id,"demo")
        bad = dict(single,answer="ocean")
        with self.assertRaisesRegex(ValueError,"extraction mismatch"):
            audit(bad,[first],q,self.id,"demo")
        malformed = dict(first, id="bad",text="hav (nb) = sea (en)")
        self.assertEqual(find_grounded([first,malformed],q)["status"],"needs_review")

    def test_definition_replay_and_ambiguity(self):
        from role_find import find_grounded
        from answer_audit import audit
        rows,_ = load_index(self.root,self.id,True)
        base=next(r for r in rows if r["title"]=="Hav")
        row=dict(base,id="fictional-definition",title="Eksempelord",text="eksempelord (nb): et fiktivt ord i en prøve.")
        q="Hva betyr ordet eksempelord?"
        result=find_grounded([row],q)
        self.assertEqual(result["answer"],"et fiktivt ord i en prøve.")
        self.assertEqual(result["evidence"][0]["quote"],row["text"])
        out=dict(question=q,corpus_id=self.id,corpus_mode="demo",status="grounded_answer",
                 answer=result["answer"],evidence=result["evidence"])
        self.assertTrue(audit(out,[row],q,self.id,"demo")["extraction_replayed"])
        second=dict(row,id="other-definition",text="eksempelord (nb): et annet fiktivt ord.")
        self.assertEqual(find_grounded([row,second],q)["status"],"ambiguous")
        self.assertIsNone(find_grounded([dict(row,kind="subject")],q))

    def test_dictionary_literal_punctuation_and_generic_question(self):
        from role_find import find_grounded
        from answer_audit import audit
        rows,_=load_index(self.root,self.id,True)
        base=next(r for r in rows if r["title"]=="Hav")
        term="fiktiv prøve (a, b) er ikke det samme som c!"
        meaning="Et oppdiktet uttrykk for denne testen."
        row=dict(base,id="long-definition",title=term,text=f"{term} (nb): {meaning}")
        for q in (f"Hva betyr {term}?",f"Hva betyr «{term}»?",f"Hva er «{term}»?",f"Hva er ordet «{term}»?"):
            found=find_grounded([row],q)
            self.assertEqual(found["answer"],meaning)
            response=dict(question=q,corpus_id=self.id,corpus_mode="demo",status="grounded_answer",
                          answer=found["answer"],evidence=found["evidence"])
            self.assertTrue(audit(response,[row],q,self.id,"demo")["extraction_replayed"])
            conflict=dict(row,id="other-definition",text=f"{term} (nb): En annen betydning.")
            self.assertEqual(find_grounded([row,conflict],q)["status"],"ambiguous")
            with self.assertRaisesRegex(ValueError,"selection mismatch"):
                audit(response,[row,conflict],q,self.id,"demo")
        self.assertIsNone(find_grounded([row],"Hva betyr «fiktiv prøve»?"))
        self.assertIsNone(find_grounded([row],"Hva er det?"))

    def test_explicit_expression_questions_and_negation(self):
        from role_find import find_grounded
        from answer_audit import audit
        rows,_ = load_index(self.root,self.id,True)
        base=next(r for r in rows if r["title"]=="Hav")
        term="å samle blå prikker"
        meaning="Et oppdiktet uttrykk i en syntetisk prøve."
        row=dict(base,id="synthetic-idiom",title=term,text=f"{term} (nb): {meaning}")
        for prefix in ("Hva betyr uttrykket", "Hva betyr ordtaket", "Hva er uttrykket", "Hva er ordtaket"):
            for name in (term,f"«{term}»"):
                q=f"{prefix} {name}?"
                found=find_grounded([row],q)
                self.assertIsNotNone(found,q)
                self.assertEqual(found["answer"],meaning)
                response=dict(question=q,corpus_id=self.id,corpus_mode="demo",status="grounded_answer",
                              answer=found["answer"],evidence=found["evidence"])
                self.assertTrue(audit(response,[row],q,self.id,"demo")["extraction_replayed"])
                conflict=dict(row,id="other-idiom",text=f"{term} (nb): En annen betydning.")
                self.assertEqual(find_grounded([row,conflict],q)["status"],"ambiguous")
        for altered in ("å ikke samle blå prikker","ikke å samle blå prikker","samle blå prikker"):
            self.assertIsNone(find_grounded([row],f"Hva betyr uttrykket «{altered}»?"))

    def test_reviewed_concept_definition_preserves_qualification(self):
        from historygo_text import export
        from knowledge import normalize
        from role_find import find_grounded
        from answer_audit import audit
        import hashlib, json
        term="Fiktivt system"
        meaning="I denne prøven: et system med to deler, men ikke en påstand om virkeligheten."
        doc={"sections":[],"concepts":[{"id":"c","term":term,"definition":meaning}]}
        raw=json.dumps(doc).encode()
        review={"layout":"fagverk","path":"data/fagverk/demo.json","revision":"a"*40,
                "sha256":hashlib.sha256(raw).hexdigest(),
                "records":{"concept:c":{"training_approved":True,"redistribution_approved":True,
                         "public_content":True,"rights":"Synthetic fixture","reviewer":"test",
                         "group_id":"synthetic","canonical_fact_ids":["test:meaning"]}}}
        row=normalize(export(raw,review)[0])
        q="Hva er fiktivt system?"
        found=find_grounded([row],q)
        self.assertEqual(found["status"],"answered")
        self.assertEqual(found["answer"],meaning)
        response=dict(question=q,corpus_id=self.id,corpus_mode="demo",status="grounded_answer",
                      answer=found["answer"],evidence=found["evidence"])
        self.assertTrue(audit(response,[row],q,self.id,"demo")["extraction_replayed"])
        # A generic source or mixed provenance cannot borrow definition privileges.
        other=dict(row,id="other")
        other.pop("evidence")
        self.assertEqual(find_grounded([other],q)["status"],"needs_review")
        mixed=dict(row,evidence=row["evidence"]+[{"source":row["source"]}])
        self.assertEqual(find_grounded([mixed],q)["status"],"needs_review")
        self.assertEqual(find_grounded([row,other],q)["status"],"needs_review")
        # Explicit hypotheses and questions still require editorial review.
        for text in ("Hypotesen er at dette systemet virker.","Hva er dette systemet?"):
            self.assertEqual(find_grounded([dict(row,text=text)],q)["status"],"needs_review")

    def test_exact_punctuated_topic_in_explanation_questions(self):
        from role_find import find_grounded
        rows,_=load_index(self.root,self.id,True)
        row=dict(next(r for r in rows if r["id"]=="demo-4"),id="compound-topic",
                 title="Måle- og prøvebeskrivelse",text="Dette er en syntetisk beskrivelse.")
        for q in ("Forklar måle- og prøvebeskrivelse", "Hva vet vi om «Måle- og prøvebeskrivelse»?",
                  "Kan du forklare måle- og prøvebeskrivelse?"):
            self.assertEqual(find_grounded([row],q)["answer"],row["text"])

    def test_generic_definition_never_hides_an_exact_subject_conflict(self):
        from role_find import find_grounded
        rows,_=load_index(self.root,self.id,True)
        subject=next(r for r in rows if r["id"]=="demo-4")
        lexical=dict(subject,id="word",kind="language",text="Fotosyntese (nb): Et fiktivt oppslag.")
        self.assertEqual(find_grounded([lexical,subject],"Hva er fotosyntese?")["evidence"][0]["record_id"],"demo-4")
        self.assertEqual(find_grounded([lexical,dict(subject,text="Hypotesen er at dette er riktig.")],"Hva er fotosyntese?")["status"],"needs_review")
        self.assertEqual(find_grounded([lexical,subject],"Hva er ordet fotosyntese?")["evidence"][0]["record_id"],"word")

    def test_cached_and_uncached_search_are_identical(self):
        from aha_assistant import VerifiedIndexCache
        from unittest.mock import patch
        import aha_assistant
        rows,_=load_index(self.root,self.id,True)
        cache=VerifiedIndexCache(self.root,self.id,True)
        cases=[(r["title"],None) for r in rows]+[
            ("Hvem fant?",None),("Hva er det?",None),
            (rows[0]["title"],rows[0]["title"]),("kvantebananzxyz",None)]
        with patch("aha_assistant.parse_index",wraps=aha_assistant.parse_index) as parse:
            for q,topic in cases:
                result=ask(self.root,self.id,q,True,topic=topic,index_cache=cache)
                self.assertEqual(result,ask(self.root,self.id,q,True,topic=topic))
            self.assertEqual(parse.call_count,len(cases)+1)

    def test_cached_bytes_are_still_verified_after_tampering(self):
        from aha_assistant import VerifiedIndexCache
        cache=VerifiedIndexCache(self.root,self.id,True)
        ask(self.root,self.id,"Bok",True,index_cache=cache)
        for name in ("manifest.json","manifest.sha256","retrieval/search.jsonl"):
            p=self.root/name
            original=p.read_bytes()
            p.write_bytes(b"changed"+original[7:])
            with self.assertRaises(ValueError):
                ask(self.root,self.id,"Bok",True,index_cache=cache)
            p.write_bytes(original)
            ask(self.root,self.id,"Bok",True,index_cache=cache)
        with self.assertRaises(ValueError):
            ask(self.root,self.id,"Bok",False,index_cache=cache)
        with self.assertRaises(ValueError):
            ask(self.root,"0"*64,"Bok",True,index_cache=cache)

    def test_response_mutation_does_not_change_cached_index(self):
        from aha_assistant import VerifiedIndexCache
        rows,_=load_index(self.root,self.id,True)
        q=rows[0]["title"]
        cache=VerifiedIndexCache(self.root,self.id,True)
        original=ask(self.root,self.id,q,True,index_cache=cache)
        altered=ask(self.root,self.id,q,True,index_cache=cache)
        altered["evidence"][0]["citations"][0]["revision"]="changed"
        altered["evidence"][0]["quote"]="fake"
        self.assertEqual(ask(self.root,self.id,q,True,index_cache=cache),original)

if __name__=="__main__":
    unittest.main()
