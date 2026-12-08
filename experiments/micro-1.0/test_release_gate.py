import copy
import unittest
from unittest.mock import patch
from release_gate import check, CHECKS, VIEWPORTS

REV="a"*40
SITE={"site_sha256":"b"*64,"records":10,"parameters":136960,"files":{}}
PARITY={"parity_cases":4,"greedy_sequences_match":True,"max_logit_error":1e-6}


def browsers():
    return [{"engine":engine,"site_sha256":SITE["site_sha256"],"synthetic_records":10,
             "checks":[{"width":w,"height":h,**{k:True for k in CHECKS}}
                       for w,h in sorted(VIEWPORTS)]}
            for engine in ("chromium","webkit")]


class GateTests(unittest.TestCase):
    @patch("release_gate.inspect_site",return_value=SITE)
    def test_demo_not_production(self,_):
        report=check("site",PARITY,browsers(),REV)
        self.assertEqual(report["status"],"synthetic_demo_verified")
        self.assertFalse(report["production_ready"])

    @patch("release_gate.inspect_site",return_value=SITE)
    def test_missing_engine_and_viewport(self,_):
        with self.assertRaises(ValueError):
            check("site",PARITY,browsers()[:1],REV)
        reports=browsers()
        reports[0]["checks"].pop()
        with self.assertRaises(ValueError):
            check("site",PARITY,reports,REV)

    @patch("release_gate.inspect_site",return_value=SITE)
    def test_site_binding(self,_):
        reports=browsers()
        reports[1]["site_sha256"]="c"*64
        with self.assertRaises(ValueError):
            check("site",PARITY,reports,REV)

    @patch("release_gate.inspect_site",return_value=SITE)
    def test_failed_browser_check(self,_):
        reports=browsers()
        reports[0]["checks"][0]["grounded"]=False
        with self.assertRaises(ValueError):
            check("site",PARITY,reports,REV)

    @patch("release_gate.inspect_site",return_value=SITE)
    def test_parity_failure(self,_):
        for bad in (float("nan"),0.001,-1):
            with self.assertRaises(ValueError):
                check("site",{**PARITY,"max_logit_error":bad},browsers(),REV)
