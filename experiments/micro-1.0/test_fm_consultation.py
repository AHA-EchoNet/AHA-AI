"""Cross-repo integration tests using actual engine-generated fictional cases."""
import argparse
import copy
import json
from pathlib import Path
from fm_consultation import analyze,validate,load_specialist,read_json,require
def run(fixtures,checkpoint):
    doc=read_json(fixtures,512000)
    require(doc["format"]=="fm-aha-consultation-fixtures.v1" and doc["mode"]=="synthetic-only" and len(doc["cases"])==4,"Wrong fixtures")
    a,b,c,d=doc["cases"];checks=0
    def check(ok,name):
        nonlocal checks
        require(ok,name);checks+=1
    def codes(r):return {f["code"] for f in r["findings"]}
    def rejects(packet):
        try:validate(packet)
        except ValueError:return True
        return False
    before=json.dumps(doc,sort_keys=True)
    r=[analyze(p) for p in (a,b,c,d)]
    check([x["status"] for x in r]==["over_guidance","blocked","review","insufficient_evidence"],"Expected statuses")
    check("promise_physical_conflict" in codes(r[1]),"Injury/commitment conflict")
    check("hypothetical_promise" in codes(r[2]),"Hypothesis is not actual outcome")
    check("physical" in r[3]["unknown"],"Missing physical")
    check("psychology" in r[2]["unknown"],"Missing psychology")
    check(all(x["engine_authority"] and not x["execution"] for x in r),"Engine authority")
    check("team_tactics" in codes(r[0]),"Team evidence")
    check(all(not x["neural_specialist_loaded"] for x in r),"Optional model")
    check("PRIVATE" not in before and "private-player" not in before,"No identifiers")
    bad=copy.deepcopy(a);bad["playerName"]="private";check(rejects(bad),"Reject identity")
    bad=copy.deepcopy(a);bad["physical"]["extra"]=12;check(rejects(bad),"Reject unknown field")
    bad=copy.deepcopy(b);bad["physical"]["recommendedMinutes"]=90;check(rejects(bad),"Reject unsafe injury restriction")
    bad=copy.deepcopy(a);bad["history"]["promises"][0]["engineStatus"]="fulfilled";check(rejects(bad),"Reject inconsistent status")
    bad=copy.deepcopy(a);bad["history"]["counts"]["active"]=0;check(rejects(bad),"Reject inconsistent count")
    bad=copy.deepcopy(a);bad["proposedMinutes"]=200;check(rejects(bad),"Reject minutes")
    bad=copy.deepcopy(a);bad["asOf"]["day"]=8;check(rejects(bad),"Reject date")
    bad=copy.deepcopy(a);bad["physical"]["currentLoad"]=float("nan");check(rejects(bad),"Reject nonfinite fact")
    bad=copy.deepcopy(a);bad["version"]="unknown";check(rejects(bad),"Reject schema")
    forced=analyze(b,lambda f:{"prediction":"fulfilled","confidence":0.999})
    check(forced["promise_model_diagnostics"][0]["modelStatus"]=="disagreement","Detect wrong model")
    check(forced["promise_model_diagnostics"][0]["engineStatus"]=="active","Preserve truth")
    check(forced["findings"]==r[1]["findings"] and forced["status"]==r[1]["status"],"Wrong model cannot change advice")
    predictor=load_specialist(checkpoint)
    learned=[analyze(p,predictor) for p in (a,b,c,d)]
    check(all(x["neural_specialist_loaded"] for x in learned),"Actual weights loaded")
    diag=[d for x in learned for d in x["promise_model_diagnostics"]]
    check(len(diag)==3 and all(d["modelStatus"] in ("agreement","disagreement") for d in diag),"Actual model inference")
    check(all(x["findings"]==y["findings"] and x["status"]==y["status"] for x,y in zip(learned,r)),"Learned result cannot override authority")
    check(json.dumps(doc,sort_keys=True)==before,"No input mutation")
    print("AHA_FM_CONSULTATION "+json.dumps({"checks":checks,"fixtures":4,"neural_predictions":len(diag),"agreement":sum(d["modelStatus"]=="agreement" for d in diag),"engine_authority":True},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--fixtures",type=Path,required=True);p.add_argument("--checkpoint",type=Path,required=True)
    a=p.parse_args();run(a.fixtures,a.checkpoint)
