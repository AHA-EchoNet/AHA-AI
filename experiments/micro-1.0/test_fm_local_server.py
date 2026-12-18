"""Actual HTTP tests; all inputs are fictional engine-generated packets."""
import argparse
import copy
import http.client
import json
from pathlib import Path
from threading import Thread
from fm_consultation import load_specialist,read_json,require,analyze
from fm_local_server import make_server,trusted_origin,PATH

ORIGIN="http://127.0.0.1:8099"
TOKEN="a"*64

def run(fixtures,checkpoint):
    fixture=read_json(fixtures,512000)
    a,b,c,d=fixture["cases"]
    predict=load_specialist(checkpoint);calls=[]
    def counted(facts):
        calls.append(dict(facts));return predict(facts)
    checks=0
    def check(ok,message):
        nonlocal checks
        require(ok,message);checks+=1
    with make_server(ORIGIN,TOKEN,counted,port=0) as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        port=server.server_port
        base={"Origin":ORIGIN,"Authorization":"Bearer "+TOKEN,"Content-Type":"application/json"}
        def req(method="POST",path=PATH,packet=a,headers=None,raw=None):
            h={**base,**(headers or {})}
            for key in [k for k,v in h.items() if v is None]:del h[key]
            body=(json.dumps(packet).encode() if raw is None else raw) if method=="POST" else None
            con=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
            try:
                con.request(method,path,body=body,headers=h);res=con.getresponse();data=res.read()
                return res.status,dict(res.getheaders()),json.loads(data) if data else None
            finally:con.close()
        try:
            check(server.server_address[0]=="127.0.0.1","Loopback-only bind")
            pre={"Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"authorization, content-type","Authorization":None}
            status,h,_=req("OPTIONS",headers=pre)
            check(status==204 and h.get("Access-Control-Allow-Origin")==ORIGIN,"Exact origin preflight")
            check(h.get("Access-Control-Allow-Headers")=="Authorization, Content-Type" and h.get("Access-Control-Allow-Credentials") is None,"No credentialed CORS")
            status,h,_=req("OPTIONS",headers={**pre,"Access-Control-Request-Private-Network":"true"})
            check(status==204 and h.get("Access-Control-Allow-Private-Network")=="true","Explicit trusted-origin PNA")
            status,h,_=req("OPTIONS",headers={**pre,"Origin":"https://evil.example"})
            check(status==403 and "Access-Control-Allow-Origin" not in h,"Reject foreign preflight")
            check(req("OPTIONS",headers={**pre,"Access-Control-Request-Method":"DELETE"})[0]==403,"Reject method")
            check(req("OPTIONS",headers={**pre,"Access-Control-Request-Headers":"authorization, x-extra"})[0]==403,"Reject extra header")
            check(req(headers={"Origin":None})[0]==403,"Reject missing origin")
            check(req(headers={"Origin":"null"})[0]==403,"Reject opaque origin")
            check(req(headers={"Host":"evil.example"})[0]==403,"Reject DNS rebinding host")
            check(req(headers={"Authorization":"Bearer "+"b"*64})[0]==401,"Wrong token")
            check(req(headers={"Authorization":None})[0]==401,"Missing token")
            check(req(headers={"Content-Type":"text/plain"})[0]==415,"Reject other content type")
            check(req(path="/api/other")[0]==404,"Reject unknown route")
            check(req("GET")[0]==405,"Reject GET")
            check(req(raw=b"x"*128001)[0]==413,"Reject oversized body")
            check(req(raw=b'{"version":1,"version":2}')[0]==400,"Reject duplicate JSON fields")
            check(req(raw=b'{"value":NaN}')[0]==400,"Reject nonfinite JSON")
            bad=copy.deepcopy(a);bad["playerName"]="private"
            check(req(packet=bad)[0]==400,"Reject identity field")
            check(len(calls)==0,"No inference on rejected or preflight requests")
            results=[]
            for p in (a,b,c,d):
                status,h,result=req(packet=p);results.append(result)
                check(status==200 and h.get("Cache-Control")=="no-store","Authorized no-store analysis")
                local=analyze(p)
                check(result["status"]==local["status"] and result["findings"]==local["findings"] and result["execution"] is False,"Engine authority retained")
            check(len(calls)==3,"Actual neural inference on three records")
            check(all(r["neural_specialist_loaded"] for r in results),"Loaded specialist indicated")
            check("Set-Cookie" not in h,"No cookies issued")
            check(TOKEN not in json.dumps(results),"Token not returned")
            check(results[1]["status"]=="blocked","Injury remains blocked")
        finally:server.shutdown();worker.join(timeout=5)
    for origin in ("*","null","http://example.com","https://example.com/path","https://user@example.com","https://example.com?x=1"):
        try:trusted_origin(origin)
        except ValueError:checks+=1
        else:raise ValueError("Unsafe origin accepted")
    print("AHA_FM_LOCAL_SERVER "+json.dumps({"checks":checks,"fixtures":4,"neural_predictions":len(calls),"engine_authority":True,"bind":"127.0.0.1"},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--fixtures",type=Path,required=True);p.add_argument("--checkpoint",type=Path,required=True)
    a=p.parse_args();run(a.fixtures,a.checkpoint)
