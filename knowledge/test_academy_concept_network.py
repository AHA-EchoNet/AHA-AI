import copy
import json
import unittest
from academy_concept_network import build, validate, candidates, explore, exercise_links, prepare, summary
from pilot_quality_audit import digest

class ConceptNetworkTests(unittest.TestCase):
    def sheet(self,text):
        return dict(format="aha-literature-review-worksheet-v1",archive_sha256="a"*64,
            works=[dict(path="fixture.xml",xml_sha256="b"*64,passages=[dict(risk="yellow",
            item=dict(source="literature",locator=["fixture.xml",1],text=text,
                      sha256=digest(text),group="fixture",split="validation"))])])

    def test_graph_counts_and_hypotheses(self):
        g=build()
        self.assertTrue(validate(g))
        self.assertEqual(len(g["nodes"]),27)
        self.assertEqual(len(g["edges"]),28)
        self.assertEqual(g["verified_claims"],0)
        self.assertTrue(all(e["status"]=="authored_hypothesis" for e in g["edges"]))

    def test_multiple_senses(self):
        self.assertEqual(candidates("Kunde"),["ability","customer","possibility"])
        self.assertEqual(candidates("stand"),["condition","status"])
        self.assertEqual(candidates("pligt"),candidates("plikt"))
        self.assertEqual(candidates("unknown"),[])

    def test_broader_direction(self):
        self.assertEqual([r["target"] for r in explore("obligation-contract",relation="broader")],["obligation"])
        self.assertEqual(explore("obligation",relation="broader"),[])

    def test_paths_bounded_and_not_inferences(self):
        results=explore("formation-cultural",max_hops=2)
        self.assertTrue(results)
        self.assertEqual(len({r["target"] for r in results}),len(results))
        for r in results:
            self.assertLessEqual(len(r["path"]),2)
            self.assertFalse(r["inferred_claim"])
            self.assertEqual(r["path"][0]["from_id"],"formation-cultural")
            self.assertEqual(r["path"][-1]["to_id"],r["target"])
        self.assertEqual(explore("formation-cultural",max_hops=0),[])
        for args in (dict(max_hops=4),dict(max_hops=True),dict(relation="entails")):
            with self.assertRaises(ValueError):
                explore("formation-cultural",**args)

    def test_duplicate_and_invalid_edges(self):
        for mode in ("duplicate","reverse_duplicate","bad_endpoint","verified","self"):
            g=build()
            e=copy.deepcopy(g["edges"][0])
            if mode=="reverse_duplicate":
                e["source"],e["target"]=e["target"],e["source"]
            elif mode=="bad_endpoint":
                e["target"]="missing"
            elif mode=="verified":
                e["status"]="verified"
            elif mode=="self":
                e["target"]=e["source"]
            g["edges"].append(e)
            with self.assertRaises(ValueError):
                validate(g)

    def test_hierarchy_cycle(self):
        g=build()
        g["edges"].append(dict(source="obligation",target="obligation-contract",
            relation="broader",question="Cycle",status="authored_hypothesis"))
        with self.assertRaises(ValueError):
            validate(g)

    def test_exercise_links_and_abstention(self):
        links=exercise_links()
        self.assertEqual(len(links),16)
        self.assertEqual({l["exercise_id"] for l in links if l["sense_id"] is None},
                         {"stand-uncertain","aere-uncertain"})
        self.assertTrue(all(not l["historical_claim_verified"] for l in links))

    def test_private_source_replay(self):
        text="Han kunde tale om ære, pligt og dannelse."
        sheet=self.sheet(text)
        before=copy.deepcopy(sheet)
        study=prepare(sheet)
        self.assertEqual(sheet,before)
        row=study["rows"][0]
        self.assertEqual(row["original_text"],text)
        self.assertEqual(row["source"]["split"],"validation")
        self.assertEqual(len(row["annotations"]),4)
        for a in row["annotations"]:
            self.assertEqual(text[a["start"]:a["end"]],a["original"])
            self.assertIsNone(a["selected_sense"])
        report=summary(study)
        self.assertEqual(report["authentic_occurrences"],4)
        self.assertEqual(report["ambiguous_occurrences"],4)
        self.assertEqual(report["training_approved"],0)
        self.assertNotIn(text,json.dumps(report))
        self.assertNotIn("fixture.xml",json.dumps(report))

    def test_reject_altered_review(self):
        for k,v in (("selected_sense","ability"),("candidate_senses",["ability"]),
                    ("decision","approved"),("start",999)):
            study=prepare(self.sheet("Han kunde komme."))
            study["rows"][0]["annotations"][0][k]=v
            with self.assertRaises(ValueError):
                summary(study)

    def test_no_match_and_blocked(self):
        self.assertEqual(summary(prepare(self.sheet("Hvad?")))["authentic_occurrences"],0)
        sheet=self.sheet("Han kunde komme.")
        sheet["works"][0]["passages"][0]["risk"]="red"
        with self.assertRaises(ValueError):
            prepare(sheet)

if __name__=="__main__":
    unittest.main()
