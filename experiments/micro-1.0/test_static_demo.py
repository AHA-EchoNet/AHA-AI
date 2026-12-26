import tempfile
import unittest
import json
import re
import shutil
import subprocess
from pathlib import Path

from build_static_demo import build, build_single_file, DEMO, ROLE_DEMO, STUDY_DEMO
from aha_assistant import load_index
from freeze_corpus import freeze
from role_find import find_grounded, scope_rows


class StaticDemoTests(unittest.TestCase):
    def test_demo_files_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"site"
            report=build(out)
            self.assertEqual(report["mode"],"demo")
            self.assertEqual({p.name for p in out.iterdir()},
                             {"index.html","style.css","app.js","search.js","data.js",".nojekyll"})
            raw=(out/"data.js").read_text()
            rows=json.loads(raw.removeprefix("globalThis.AHA_DEMO = ").strip().removesuffix(";"))["rows"]
            self.assertTrue(rows)
            self.assertEqual(len(rows),report["records"])
            self.assertTrue(all(r["kind"]!="quiz" and r["id"].startswith("demo-") for r in rows))
            self.assertNotIn("Tidevann",raw)
            with self.assertRaises(FileExistsError):
                build(out)

    @unittest.skipUnless(shutil.which("node"),"The JS parity test requires Node")
    def test_two_concept_static_parity(self):
        from build_static_demo import source_routes
        from role_find import compare_topics
        source={"url":"https://example.invalid","revision":"demo"}
        a=dict(id="first",kind="subject",language="nb",title="Alfa",
               text="Dette er den første fiktive beskrivelsen.",source=source)
        b=dict(a,id="second",title="Beta og gamma",text="Dette er den andre fiktive beskrivelsen.")
        js="""const {findGrounded}=require(process.argv[1]);const x=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(findGrounded(x.data,x.question)));"""
        for case in ([a,b],[a],[a,b,dict(b,id="duplicate")],[a,dict(b,kind="writing")]):
            data=dict(mode="demo",routes=source_routes(case),rows=case)
            for question in ("Sammenlign alfa og «Beta og gamma»",
                "Hva er forskjellen på «Beta og gamma» og alfa?",
                "Sammenlign alfa og beta og gamma","Sammenlign alfa og alfa",
                "Hva er forskjellen mellom alfa og ukjent?"):
                expected=compare_topics(case,question)
                result=json.loads(subprocess.run(["node","-e",js,str(Path(__file__).with_name("static_demo")/"search.js")],
                    input=json.dumps(dict(data=data,question=question)),text=True,capture_output=True,check=True).stdout)
                self.assertEqual(result["status"],expected["status"],question)
                if expected["status"]=="compared":
                    self.assertEqual([x["source"]["id"] for x in result["sides"]],
                                     [x["record_id"] for x in expected["evidence"]])
                    self.assertEqual([x["quote"] for x in result["sides"]],
                                     [x["quote"] for x in expected["evidence"]])

    @unittest.skipUnless(shutil.which("node"),"The JS parity test requires Node")
    def test_dictionary_routes_share_literal_backend_selection(self):
        from build_static_demo import source_routes
        # Isolated synthetic definitions, not actual language-register data.
        word="prøve (a, b)"
        rows=[dict(id="word",kind="language",language="nb",title=word,
                   text=f"{word} (nb): Et oppdiktet uttrykk.",source={"url":"https://example.invalid","revision":"demo"}),
              dict(id="subject",kind="subject",language="nb",title=word,
                   text="Dette er en illustrasjon.",source={"url":"https://example.invalid","revision":"demo"})]
        definition="Hva betyr «"+word+"»?"
        subject="Hva er «"+word+"»?"
        for case in (rows,rows[:1],rows+[dict(rows[0],id="second",text=f"{word} (nb): En annen betydning.")]):
            data=dict(mode="demo",routes=source_routes(case),rows=case)
            for question in (definition,subject):
                r=find_grounded(case,question)
                js="""const {findGrounded}=require(process.argv[1]);const x=JSON.parse(require('fs').readFileSync(0,'utf8'));const y=findGrounded(x.data,x.question);console.log(JSON.stringify(y));"""
                result=json.loads(subprocess.run(["node","-e",js,str(Path(__file__).with_name("static_demo")/"search.js")],
                    input=json.dumps(dict(data=data,question=question)),text=True,capture_output=True,check=True).stdout)
                self.assertEqual(result["status"],r["status"])
                if r["status"]=="answered":
                    self.assertEqual(result["source"]["id"],r["evidence"][0]["record_id"])
                    self.assertEqual(result["answer"],r["answer"])

    @unittest.skipUnless(shutil.which("node"),"The JS parity test requires Node")
    def test_explicit_expression_routes_do_not_get_shadowed(self):
        from build_static_demo import source_routes
        term="å samle blå prikker"
        source={"url":"https://example.invalid","revision":"demo"}
        word=dict(id="expression",kind="language",language="nb",title=term,
                  text=f"{term} (nb): Et oppdiktet uttrykk.",source=source)
        misleading=dict(id="subject",kind="subject",language="nb",title="uttrykket "+term,
                        text="Dette er ikke selve uttrykket.",source=source)
        prefixed=dict(word,id="prefixed",title="uttrykket "+term,
                      text=f"uttrykket {term} (nb): En helt annen demonstrasjon.")
        q1="Hva betyr uttrykket "+term+"?"
        q2="Hva er uttrykket "+term+"?"
        q3="Hva betyr «uttrykket "+term+"»?"
        js="""const {findGrounded}=require(process.argv[1]);const x=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(findGrounded(x.data,x.question)));"""
        for case in ([word,misleading,prefixed],[misleading],[prefixed],[word]):
            data=dict(mode="demo",routes=source_routes(case),rows=case)
            for question in (q1,q2,q3,"Hva betyr ordtaket «"+term+"»?"):
                r=find_grounded(case,question)
                result=json.loads(subprocess.run(["node","-e",js,str(Path(__file__).with_name("static_demo")/"search.js")],
                    input=json.dumps(dict(data=data,question=question)),text=True,capture_output=True,check=True).stdout)
                if r is None:
                    self.assertIsNone(result,question)
                else:
                    self.assertEqual(result["status"],r["status"],question)
                    if r["status"]=="answered":
                        self.assertEqual(result["source"]["id"],r["evidence"][0]["record_id"],question)
                        self.assertEqual(result["answer"],r["answer"],question)

    @unittest.skipUnless(shutil.which("node"),"The JS parity test requires Node")
    def test_qualified_concept_definition_static_parity(self):
        from build_static_demo import source_routes
        from knowledge import normalize
        source={"url":"https://example.invalid","revision":"demo","rights":"synthetic","reviewer":"test"}
        row=normalize(dict(id="definition",kind="subject",language="nb",title="Måle- og prøvebeskrivelse",
                 approved=True,public_content=True,group_id="test",canonical_fact_ids=["fixture:concept"],
                 source=source,origin={"record_key":"concept:c","claim_ids":[],"trace_type":"concept_definition"},
                 content={"text":"I denne prøven: en beskrivelse, ikke et bevis."}))
        js="""const {findGrounded}=require(process.argv[1]);const x=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(findGrounded(x.data,x.question)));"""
        for case in ([row],[dict(row,evidence=row["evidence"]+[{"source":source}])]):
            data=dict(mode="demo",routes=source_routes(case),rows=case)
            for q in ("Hva er måle- og prøvebeskrivelse?","Forklar «måle- og prøvebeskrivelse»","Hva vet vi om måle- og prøvebeskrivelse?"):
                r=find_grounded(case,q)
                res=json.loads(subprocess.run(["node","-e",js,str(Path(__file__).with_name("static_demo")/"search.js")],
                     input=json.dumps(dict(data=data,question=q)),text=True,capture_output=True,check=True).stdout)
                self.assertEqual(res["status"],r["status"],q)
                if r["status"]=="answered":
                    self.assertEqual(res["answer"],row["text"])
    def test_single_file_has_only_inline_assets_and_hashed_csp(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"site"
            build(out)
            html=Path(tmp)/"aha.html"
            build_single_file(out,html)
            page=html.read_text(encoding="utf-8")
            self.assertNotRegex(page,r'<(?:script|link)\b[^>]+(?:src|href)=')
            self.assertEqual(len(re.findall(r"'sha256-[\w+/=]+'",page)),4)
            self.assertIn("default-src 'none'",page)
            self.assertNotIn("unsafe-inline",page)
            self.assertIn("Vaktlogg Pakkhuset",page)
            self.assertNotIn("AHA_MICRO_WEIGHTS",page)
            with self.assertRaises(FileExistsError):
                build_single_file(out,html)

    @unittest.skipUnless(shutil.which("node"),"The JS parity test requires Node")
    def test_static_choice_matches_the_backend_across_questions_and_topics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            out=root/"site"
            build(out)
            raw=(out/"data.js").read_text(encoding="utf-8")
            data=json.loads(raw.removeprefix("globalThis.AHA_DEMO = ").strip().removesuffix(";"))
            corpus=root/"corpus"
            report=freeze([DEMO,ROLE_DEMO,STUDY_DEMO],corpus,demo=True)
            rows,_=load_index(corpus,report["corpus_id"],True)
            cases=[]
            expected=[]
            for question in (*data["routes"]["questions"], " HVEM  ÅPNA? ", "Hva er fotosyntese?"):
                for topic in ("","Pakkhuset","Verkstedet","Vaktlogg Sidebygget","Ukjent tittel"):
                    cases.append([question,topic])
                    result=find_grounded(scope_rows(rows,topic),question)
                    if result is None:
                        expected.append(None)
                    elif result["status"] == "answered":
                        item,=result["evidence"]
                        expected.append({"status":"answered","answer":result["answer"],
                                         "quote":item["quote"],"id":item["record_id"]})
                    else:
                        expected.append({"status":result["status"],
                                         "titles":[r["title"] for r in result["candidates"]]})
            js = """
              const fs=require('node:fs');
              const {findGrounded}=require(process.argv[1]);
              const {data,cases}=JSON.parse(fs.readFileSync(0,'utf8'));
              const out=cases.map(([q,t])=>{
                const r=findGrounded(data,q,t);
                if(!r)return null;
                if(r.status==='answered')return {status:r.status,answer:r.answer,quote:r.quote,id:r.source.id};
                return {status:r.status,titles:r.titles||[]};
              });
              process.stdout.write(JSON.stringify(out));
            """
            compared=subprocess.run(["node","-e",js,str(out/"search.js")],
                                    input=json.dumps({"data":data,"cases":cases}),
                                    text=True,capture_output=True,check=True,timeout=15)
            self.assertEqual(json.loads(compared.stdout),expected)

    def test_study_demo_uses_only_retrieval_excerpts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"site"
            build(out)
            data=json.loads((out/"data.js").read_text().removeprefix("globalThis.AHA_DEMO = ").strip().removesuffix(";"))
            plan=data["study"]
            self.assertEqual(plan["status"],"documented_plan")
            self.assertEqual([r["record_id"] for r in plan["sequence"]],
                             ["demo-study-light","demo-study-water","demo-4"])
            rows={r["id"]:r for r in data["rows"]}
            self.assertEqual(len(plan["evidence"]),2)
            for edge in plan["evidence"]:
                self.assertEqual(edge["relation"],"prerequisite_for")
                for excerpt in edge["excerpts"]:
                    self.assertEqual(excerpt["quote"],rows[excerpt["record_id"]]["text"])
