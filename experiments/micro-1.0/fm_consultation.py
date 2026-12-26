"""FM 10.0: offline scalar consultation; optional research specialist, never decision authority."""
import argparse
import json
import math
from pathlib import Path
import torch
import fm_promise_calibration as specialist

VERSION="fm-aha-consultation.v1"
LABELS=tuple(specialist.LABELS)
FIELDS=("targetMinutes","targetMatches","observedMinutes","observedMatches","openedSeason","asOfSeason")
DIMENSIONS={"balanceScore","widthScore","depthScore","buildUpScore","pressScore","restDefenseScore"}
PINNED="9ccec38ee72acfe50ff98f91ee3bb9138a6ebb37"

def require(ok,message):
    if not ok:raise ValueError(message)

def keys(value,names):
    require(type(value) is dict and set(value)==set(names),"Unexpected or missing evidence fields")

def num(x,lo,hi):
    return type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi

def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi

def unique_pairs(items):
    result={}
    for k,v in items:
        require(k not in result,"Duplicate JSON key")
        result[k]=v
    return result

def reject_constant(value):
    raise ValueError("Nonfinite JSON number")

def read_json(path,limit=128000):
    raw=Path(path).read_bytes()
    require(len(raw)<=limit,"Evidence file too large")
    return json.loads(raw,object_pairs_hook=unique_pairs,parse_constant=reject_constant)

def validate(packet):
    keys(packet,("version","mode","asOf","proposedMinutes","physical","psychology","history","teamTactics"))
    require(packet["version"]==VERSION and packet["mode"]=="read_only_simulation","Unknown contract")
    d=packet["asOf"]
    keys(d,("season","week","day"))
    require(integer(d["season"],1,10000) and integer(d["week"],1,10000) and integer(d["day"],1,7),"Invalid date")
    m=packet["proposedMinutes"]
    require(m is None or integer(m,0,90),"Invalid minutes")
    p=packet["physical"]
    if p is not None:
        keys(p,("injured","currentLoad","recommendedMinutes","alternative"))
        require(type(p["injured"]) is bool and num(p["currentLoad"],0,100) and integer(p["recommendedMinutes"],0,90),"Invalid condition")
        require(not p["injured"] or p["recommendedMinutes"]==0,"Inconsistent injury")
        alt=p["alternative"]
        if alt is not None:
            require(m is not None and type(alt) is dict and type(alt.get("eligible")) is bool,"Invalid alternative")
            if alt["eligible"]:
                keys(alt,("eligible","projectedLoad","overloadRelapseRisk","workloadTrust"))
                require(not(p["injured"] and m>0) and num(alt["projectedLoad"],0,100) and num(alt["overloadRelapseRisk"],0,1) and num(alt["workloadTrust"],0,100),"Invalid projection")
            else:
                keys(alt,("eligible",))
                require(p["injured"] and m>0,"Invalid restriction")
    psy=packet["psychology"]
    if psy is not None:
        keys(psy,("observations","satisfaction","motivation","band"))
        require(integer(psy["observations"],3,10000) and num(psy["satisfaction"],0,100) and num(psy["motivation"],0,100) and psy["band"] in ("concerned","steady","content"),"Invalid psychology")
    h=packet["history"]
    if h is not None:
        keys(h,("promises","counts","developmentPlans","developmentFollowups"))
        require(type(h["promises"]) is list and len(h["promises"])<=64,"Invalid promise inventory")
        counts={k:0 for k in LABELS}
        for row in h["promises"]:
            keys(row,(*FIELDS,"engineStatus"))
            require(integer(row["targetMinutes"],30,30) and integer(row["targetMatches"],3,3) and num(row["observedMinutes"],0,149) and integer(row["observedMatches"],0,3),"Invalid promise facts")
            require(row["observedMatches"]>0 or row["observedMinutes"]==0,"Minutes without opportunity")
            require(integer(row["openedSeason"],1,d["season"]) and integer(row["asOfSeason"],d["season"],d["season"]) and row["engineStatus"] in LABELS,"Invalid promise metadata")
            status=row["engineStatus"]
            expected="fulfilled" if row["observedMinutes"]>=30 else "broken" if row["observedMatches"]==3 else None
            require(status==expected if expected else status in ("active","expired"),"Promise status contradicts observations")
            require(status!="expired" or row["openedSeason"]<d["season"],"Invalid expiry")
            counts[status]+=1
        keys(h["counts"],LABELS)
        require(all(integer(v,0,64) for v in h["counts"].values()) and h["counts"]==counts,"Promise count mismatch")
        require(integer(h["developmentPlans"],0,10000) and integer(h["developmentFollowups"],0,h["developmentPlans"]),"Invalid training followup")
    t=packet["teamTactics"]
    if t is not None:
        keys(t,("dimension","value"))
        require(t["dimension"] in DIMENSIONS and num(t["value"],0,100),"Invalid tactical metric")
    return packet

def load_specialist(path):
    require(Path(path).stat().st_size<=1000000,"Checkpoint too large")
    c=torch.load(path,map_location="cpu",weights_only=True)
    require(type(c) is dict and c.get("mode")=="synthetic-only" and c.get("sourceCommit")==PINNED and c.get("arm")=="relations" and tuple(c.get("labels",()))==LABELS,"Unsupported research checkpoint")
    model=specialist.PromiseClassifier(12)
    model.load_state_dict(c["state_dict"],strict=True)
    require(all(bool(torch.isfinite(t).all()) for t in model.state_dict().values()),"Nonfinite weights")
    model.eval()
    @torch.no_grad()
    def predict(facts):
        if any(type(facts[k]) is not int for k in FIELDS):return None
        relative={**facts,"openedSeason":1,"asOfSeason":1+int(facts["asOfSeason"]>facts["openedSeason"])}
        x=torch.tensor([specialist.facts_vector(relative,"relations")],dtype=torch.float32)
        score=model(x)
        require(bool(torch.isfinite(score).all()),"Nonfinite prediction")
        conf,ans=score.softmax(1).max(1)
        return {"prediction":LABELS[int(ans.item())],"confidence":float(conf.item())}
    return predict

def analyze(packet,predict=None):
    validate(packet)
    p=packet["physical"];m=packet["proposedMinutes"];h=packet["history"];psy=packet["psychology"]
    findings=[];unknown=[];diagnostics=[]
    def add(code,source,detail):
        findings.append({"code":code,"source":source,"detail":detail})
    status="review"
    if p is None:
        status="insufficient_evidence";unknown.append("physical")
        add("missing_physical","football-player-condition","Fysisk tilstand mangler; kampklarhet er uavklart.")
    elif p["injured"]:
        status="blocked"
        add("injury","football-player-condition","Registrert skade har prioritet foran andre hensyn.")
    elif m is not None and m>p["recommendedMinutes"]:
        status="over_guidance"
        add("above_return_limit","football-player-condition",f"Forslaget overskrider anbefalte {p['recommendedMinutes']} minutter.")
    if p is not None and m is not None and p["alternative"] is None and not p["injured"]:
        unknown.append("minute_projection")
        if status=="review":status="insufficient_evidence"
    if p is not None and p["alternative"] and p["alternative"]["eligible"]:
        add("projected_load","football-player-condition",f"Beregnet belastning: {p['alternative']['projectedLoad']}/100.")
    if psy is None:unknown.append("psychology")
    elif psy["band"]=="concerned":
        add("motivation","football-player-motivation","Vurder dialog, ikke å ignorere skadebegrensningen.")
    if h is None:unknown.append("history")
    else:
        for i,row in enumerate(h["promises"]):
            actual=row["engineStatus"]
            diag={"record":i+1,"engineStatus":actual,"modelStatus":"not_loaded" if predict is None else "outside_model_scope"}
            if predict is not None and not(actual=="active" and row["openedSeason"]<row["asOfSeason"]):
                output=predict({k:row[k] for k in FIELDS})
                if output is not None:
                    require(output["prediction"] in LABELS and num(output["confidence"],0,1),"Invalid model result")
                    diag.update(modelStatus="agreement" if output["prediction"]==actual else "disagreement",prediction=output["prediction"],confidence=output["confidence"])
            diagnostics.append(diag)
            # Neural output is never used to produce findings or change status.
            if actual=="active" and row["openedSeason"]==row["asOfSeason"]:
                rem=row["targetMinutes"]-row["observedMinutes"]
                add("open_promise","football-player-promises",f"{rem} minutter gjenstår i et åpent løfte.")
                if p is not None and (p["injured"] or rem>p["recommendedMinutes"]):
                    add("promise_physical_conflict","football-player-condition + football-player-promises","Restløftet kan ikke dekkes innenfor anbefalt dose i denne kampen.")
                if m is not None and p is not None and p["alternative"] and p["alternative"]["eligible"] and m<=p["recommendedMinutes"] and m>=rem:
                    add("hypothetical_promise","football-player-promises","Valgt dose kan dekke restminutter ved gjennomført tilgjengelig kamp. Løftet er fortsatt åpent.")
        if h["counts"]["broken"]:add("broken_history","football-manager-review","Vurder realistiske løfter.")
        if h["developmentPlans"]>h["developmentFollowups"]:add("training_followup","football-manager-review","Manglende dokumentasjon er ikke bevis på manglende trening.")
    t=packet["teamTactics"]
    if t is None:unknown.append("team_tactics")
    else:add("team_tactics","football-matchday-engine",f"Observert lagdimensjon: {t['dimension']} {t['value']}/100. Ingen individuell årsak påstås.")
    return {"version":"aha-fm-consultation-result.v1","mode":"offline_read_only","status":status,"findings":findings,"unknown":unknown,
            "promise_model_diagnostics":diagnostics,"engine_authority":True,"execution":False,"neural_specialist_loaded":predict is not None,
            "limitations":["Simulert karriere, ikke medisinsk vurdering av mennesker.","Eksperimentell modell, selvsikkerhet garanterer ikke riktighet.","Ingen fritekstgenerering, nettverk eller automatisk handling."]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True);parser.add_argument("--checkpoint",type=Path)
    args=parser.parse_args()
    print(json.dumps(analyze(read_json(args.input),load_specialist(args.checkpoint) if args.checkpoint else None),ensure_ascii=False,indent=2))

if __name__=="__main__":main()
