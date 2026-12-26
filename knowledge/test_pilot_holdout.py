import copy
import json
import unittest

from knowledge import split_for
from pilot_holdout import prepare_holdout, paired_losses, summary
from pilot_quality_audit import digest
from test_pilot_rights_registry import REVISIONS

GROUPS = {s: ["holdout-fixture:" + str(i) for i in range(1000)
              if split_for("holdout-fixture:" + str(i)) == s][:10]
          for s in ("train", "validation", "test")}


def row(n, split="test", source="literature", group=0, text=None, **kw):
    text = text or ("Dette er en oppdiktet setning nummer %s med helt ulike ordvalg fra eksempel til eksempel." % n)
    # Put a unique token sequence in the standard fixtures to avoid shingle overlap.
    if text.startswith("Dette er en oppdiktet setning nummer "):
        text = " ".join("ord%sdel%s" % (n,i) for i in range(14)) + "."
    return dict(source=source, group=GROUPS[split][group], split=split,
                text=text, sha256=digest(text), locator=["fixture.xml", n],
                language_hint="nb", flags=[], **kw)


class HoldoutTests(unittest.TestCase):
    def setUp(self):
        self.pilot = [row(100, "train"), row(101, "validation")]

    def plan(self, candidates, **kw):
        return prepare_holdout(self.pilot, candidates, REVISIONS, **kw)

    def test_test_groups_only(self):
        p = self.plan([row(1), row(2,"train"), row(3,"validation")])
        self.assertEqual(summary(p)["candidates"], 1)
        self.assertEqual(p["excluded"]["group_overlap_or_wrong_split"], 2)
        self.assertFalse(p["rows"][0]["evaluation_approved"])

    def test_exact_and_partial_overlap(self):
        text = "En dag gikk vi sammen langs elven og så mange fugler ved vannet."
        self.pilot = [row(100,"train",text=text)]
        p = self.plan([row(1,text=text.upper()),
                       row(2,text="I går gikk vi sammen langs elven og så mange fugler ved vannet på nytt."),
                       row(3)])
        self.assertEqual(p["excluded"]["pilot_text_overlap"],2)
        self.assertEqual(summary(p)["candidates"],1)

    def test_holdout_internal_overlap(self):
        text = "En dag gikk vi sammen langs elven og så mange fugler ved vannet."
        p = self.plan([row(1,text=text), row(2,text=text.upper(),group=1)])
        self.assertEqual(summary(p)["candidates"],1)
        self.assertEqual(p["excluded"]["holdout_text_overlap"],1)

    def test_speech_deferred(self):
        p = self.plan([row(1,source="speech")])
        self.assertEqual(p["excluded"]["unsupported_source"],1)
        self.assertEqual(summary(p)["candidates"],0)

    def test_flags_and_language(self):
        a = row(1,text="Jeg heter Testperson og jeg gikk langs elven sammen med alle vennene mine.")
        b = row(2)
        b["language_hint"]="und"
        p = self.plan([a,b])
        self.assertEqual(p["excluded"]["quality_or_privacy_warning"],1)
        self.assertEqual(p["excluded"]["language_unconfirmed"],1)
        self.assertEqual(summary(p)["candidates"],0)

    def test_literary_language_reserve_does_not_approve_or_admit_other_languages(self):
        missing = dict(row(1), language_hint="missing")
        other = dict(row(2), language_hint="nn")
        municipal = dict(row(3, source="municipal"), language_hint="missing")
        wrong_split = dict(row(4, "train"), language_hint="missing")
        plan = self.plan([missing, other, municipal, wrong_split], literary_language_reserve=True)
        self.assertEqual([r["item"] for r in plan["rows"]], [missing])
        self.assertEqual(summary(plan)["literary_language_reserve"], 1)
        self.assertEqual(plan["excluded"]["language_unconfirmed"], 2)
        self.assertFalse(plan["rows"][0]["evaluation_approved"])

    def test_language_reserve_preserves_overlap_guard(self):
        text = "En dag gikk vi sammen langs elven og så mange fugler ved vannet."
        self.pilot = [row(100, "train", text=text)]
        candidate = dict(row(1, text=text.upper()), language_hint="missing")
        plan = self.plan([candidate], literary_language_reserve=True)
        self.assertEqual(plan["excluded"]["pilot_text_overlap"], 1)
        self.assertEqual(summary(plan)["candidates"], 0)

    def test_quotas_and_group_diversity(self):
        candidates=[row(i,group=i%4) for i in range(20)]
        p=self.plan(candidates,per_source=8,per_group=2)
        self.assertEqual(summary(p)["candidates"],8)
        self.assertEqual(summary(p)["groups"],4)
        self.assertEqual(p,self.plan(reversed(candidates),per_source=8,per_group=2))

    def test_distinct_sources(self):
        p=self.plan([row(1),row(2,source="municipal")],per_source=1,per_group=1)
        self.assertEqual(summary(p)["sources"],{"literature":1,"municipal":1})

    def test_digest_and_locator_integrity(self):
        a=row(1)
        with self.assertRaises(ValueError):
            self.plan([dict(a,sha256="bad")])
        with self.assertRaises(ValueError):
            self.plan([a,dict(row(2),locator=a["locator"])])

    def test_no_mutation_or_approval(self):
        candidates=[row(1),row(2)]
        before=copy.deepcopy(candidates)
        p=self.plan(candidates)
        self.assertEqual(candidates,before)
        self.assertEqual(p["evaluation_approved"],0)
        self.assertNotIn(candidates[0]["text"],json.dumps(summary(p)))
        self.assertFalse(summary(p)["production_ready"])

    def test_large_candidate_inventory(self):
        p=self.plan([row(i,group=i%10) for i in range(10000)])
        self.assertEqual(summary(p)["candidates"],60)
        self.assertEqual(summary(p)["groups"],10)


class PairedLossTests(unittest.TestCase):
    def setUp(self):
        self.a=[dict(id="a",tokens=10,nll_sum=20),dict(id="b",tokens=30,nll_sum=30)]
        self.b=[dict(id="b",tokens=30,nll_sum=24),dict(id="a",tokens=10,nll_sum=16)]

    def test_weighted_comparison(self):
        r=paired_losses(["a","b"],self.a,self.b)
        self.assertEqual(r["tokens"],40)
        self.assertEqual(r["baseline_nll"],1.25)
        self.assertEqual(r["candidate_nll"],1.0)
        self.assertTrue(r["improved"])
        self.assertFalse(r["execution_verified"])

    def test_missing_duplicate_and_extra_rows(self):
        for bad in (self.b[:1],self.b+[self.b[0]],self.b+[dict(id="c",tokens=1,nll_sum=1)]):
            with self.assertRaises(ValueError):
                paired_losses(["a","b"],self.a,bad)

    def test_token_mismatch(self):
        self.b[0]["tokens"]=29
        with self.assertRaises(ValueError):
            paired_losses(["a","b"],self.a,self.b)

    def test_invalid_loss(self):
        for value in (float("nan"),float("inf"),-1,True):
            self.b[0]["nll_sum"]=value
            with self.assertRaises(ValueError):
                paired_losses(["a","b"],self.a,self.b)

    def test_empty_or_duplicate_expected_ids(self):
        for ids in ([],["a","a"]):
            with self.assertRaises(ValueError):
                paired_losses(ids,self.a,self.b)

    def test_regression_not_improvement(self):
        self.b[0]["nll_sum"]=60
        self.assertFalse(paired_losses(["a","b"],self.a,self.b)["improved"])
