"""Fail-closed release check for the synthetic browser demo, not production AI."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

FILES={".nojekyll","index.html","style.css","app.js","search.js","data.js",
       "micro-ui.js","micro-worker.js","micro-runtime.js","micro-weights.js"}
VIEWPORTS={(390,844),(820,1180),(1180,820)}
CHECKS={"search","abstention","grounded","study","worker","clear","no_external_requests"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_bundle(path,prefix):
    raw=path.read_text(encoding="utf-8")
    if not raw.startswith(prefix) or not raw.rstrip().endswith(";"):
        raise ValueError("Unexpected bundle format")
    return json.loads(raw[len(prefix):].strip().removesuffix(";"))


def inspect_site(site):
    site=Path(site)
    if {p.name for p in site.iterdir()}!=FILES or any(
            p.is_symlink() or not p.is_file() for p in site.iterdir()):
        raise ValueError("Unexpected release files")
    data=parse_bundle(site/"data.js","globalThis.AHA_DEMO = ")
    weights=parse_bundle(site/"micro-weights.js","globalThis.AHA_MICRO_WEIGHTS = ")
    if data["mode"]!="demo" or weights["mode"]!="demo":
        raise ValueError("Only synthetic demos can pass this gate")
    rows=data["rows"]
    ids={r["id"] for r in rows}
    if (not rows or len(ids)!=len(rows) or any(
            not r["id"].startswith("demo-") or
            r["kind"] not in ("language","writing","subject","place") for r in rows)):
        raise ValueError("Unexpected demo records")
    for step in data["study"]["sequence"]:
        if step["record_id"] not in ids:
            raise ValueError("Unknown study record")
    if weights["format"]!="aha-browser-micro-v1" or weights["parameters"]!=136960:
        raise ValueError("Unexpected model profile")
    page=(site/"index.html").read_text(encoding="utf-8")
    for marker in ("default-src 'none'","worker-src 'self'","id=\"study-panel\"",
                   "id=\"micro-panel\"","id=\"ask\"","Ikke et faktasvar"):
        if marker not in page:
            raise ValueError("Required interface or policy marker missing: "+marker)
    if "unsafe-inline" in page or "unsafe-eval" in page:
        raise ValueError("Unexpected CSP exception")
    files={name:sha((site/name).read_bytes()) for name in sorted(FILES)}
    fingerprint=sha("".join(f"{name}:{digest}\n" for name,digest in files.items()).encode())
    return {"files":files,"site_sha256":fingerprint,"records":len(rows),
            "parameters":weights["parameters"]}


def check(site,parity,browsers,revision):
    if not re.fullmatch(r"[0-9a-f]{40}",revision):
        raise ValueError("Full source commit required")
    result=inspect_site(site)
    error=parity["max_logit_error"]
    if (parity["parity_cases"]!=4 or parity["greedy_sequences_match"] is not True
            or type(error) not in (float,int) or not math.isfinite(error)
            or not 0<=error<0.0002):
        raise ValueError("Model parity incomplete")
    if len(browsers)!=2 or {r["engine"] for r in browsers}!={"chromium","webkit"}:
        raise ValueError("Both browser engines required")
    for report in browsers:
        if report["site_sha256"]!=result["site_sha256"] or report["synthetic_records"]!=result["records"]:
            raise ValueError("Browser report belongs to another site")
        checks=report["checks"]
        if len(checks)!=3 or {(r["width"],r["height"]) for r in checks}!=VIEWPORTS:
            raise ValueError("Incomplete viewport coverage")
        if any(r.get(key) is not True for r in checks for key in CHECKS):
            raise ValueError("Browser acceptance check failed")
    return {"format":"aha-demo-release-gate-v1","revision":revision,**result,
            "status":"synthetic_demo_verified","parity_cases":4,"browser_combinations":6,
            "production_ready":False,
            "production_blockers":["Authorized reviewed corpus and semantic links absent",
                "Independent production model quality evaluation absent",
                "Physical iPad acceptance and deployment approval absent"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("site",type=Path)
    p.add_argument("--parity",type=Path,required=True)
    p.add_argument("--browser",type=Path,action="append",required=True)
    p.add_argument("--revision",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    read=lambda path:json.loads(path.read_text(encoding="utf-8"))
    report=check(a.site,read(a.parity),[read(p) for p in a.browser],a.revision)
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
