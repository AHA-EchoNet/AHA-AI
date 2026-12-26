"""Loopback-only AHA AI browser prototype; no accounts or stored conversations."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from aha_assistant import ask, VerifiedIndexCache
from role_find import topic_terms
from memory_sessions import MemorySessions
from intent_router import classify, guidance
from insight_demo import load_preview, load_dialectical_preview, reflect_dialectical, encounter_dialectical, conversation_preview
from reading_lab import read
from private_beta_access import PrivateBetaAccess, CHALLENGE
from private_beta_browser_login import BrowserLogin, LOGIN_HTML

STATIC=Path(__file__).resolve().parent/"web"
ASSETS={"/":("index.html","text/html; charset=utf-8"),
        "/app.js":("app.js","text/javascript; charset=utf-8"),
        "/style.css":("style.css","text/css; charset=utf-8")}
MAX_BODY=16384


def make_server(root,corpus_id,allow_demo=False,port=8765,predict=None,budget=None,insight_demo_root=None,reading_demo=False,*,beta_access=None,semantic_demo_bundle=None,local_retrieval=False,local_pending_links=None,local_pending_sha256=None):
    if local_retrieval and (allow_demo or predict is not None or budget is not None or beta_access is not None or
                            insight_demo_root is not None or reading_demo or semantic_demo_bundle is not None):
        raise ValueError("Local retrieval-only corpus cannot use model, demo, or remote beta")
    if (local_pending_links is None)!=(local_pending_sha256 is None) or (local_pending_links is not None and not local_retrieval):
        raise ValueError("Explicit local-only pending bundle and SHA-256 required")
    if beta_access is not None and not isinstance(beta_access,PrivateBetaAccess):
        raise ValueError("Explicit private beta configuration required")
    # First remote-access pilot uses only fictional data and no model.
    if beta_access is not None and (not allow_demo or predict is not None or insight_demo_root is not None or reading_demo):
        raise ValueError("Private beta requires synthetic-only read/memory pilot")
    index_cache=VerifiedIndexCache(root,corpus_id,allow_demo,local_retrieval=local_retrieval)
    _,mode,_=index_cache.read(root,corpus_id,allow_demo,local_retrieval=local_retrieval)
    if beta_access is not None:
        # A demo label alone does not establish the content is fictional.
        from tempfile import TemporaryDirectory
        from freeze_corpus import freeze
        fixture=Path(__file__).resolve().parents[2]/"knowledge"/"examples"/"demo.jsonl"
        with TemporaryDirectory() as td:
            expected=freeze([fixture],Path(td)/"fixture",demo=True)["corpus_id"]
        if mode!="demo" or corpus_id!=expected:
            raise ValueError("Private beta requires the bundled demo fixture")
    if insight_demo_root is not None and (mode!="demo" or not allow_demo):
        raise ValueError("Insight preview is synthetic-demo-only")
    insight_preview=load_preview(insight_demo_root) if insight_demo_root is not None else None
    if reading_demo and (mode!="demo" or not allow_demo):
        raise ValueError("Reading lab is synthetic-demo-only")
    dialogue_enabled=beta_access is None and ((allow_demo and mode=="demo") or local_retrieval)
    # Only explicit local synthetic fixtures may supply reviewed relations here.
    # A browser cannot submit a link bundle or approve a new link.
    if semantic_demo_bundle is not None and (not dialogue_enabled or local_retrieval):
        raise ValueError("Semantic dialogue requires local synthetic demo")
    semantic_bundle = None
    if semantic_demo_bundle is not None:
        from knowledge_graph import build_graph
        from semantic_links import validate_links
        semantic_bundle = json.loads(Path(semantic_demo_bundle).read_text(encoding="utf-8"))
        _, records = build_graph(index_cache.read(root,corpus_id,allow_demo)[0])
        validate_links(semantic_bundle,corpus_id,records)

    def connections(title, learning_plan, *, anchor_id=None):
        from knowledge_graph import build_graph, related
        from semantic_links import validate_links, neighbors
        from study_reasoning import prerequisites
        from knowledge import citations
        rows,_,_ = index_cache.read(root,corpus_id,allow_demo)
        graph,records = build_graph(rows)
        # When the dialogue has just replayed an exact grounded answer,
        # retain that same graph node, instead of guessing among identical titles.
        matches=[r for r in rows if r["title"]==title and (anchor_id is None or r["id"]==anchor_id)]
        base = dict(status="dialogue",answer=None,evidence=[],dialogue={},
                    canonical_write=False,truth_verified=False)
        if len(matches)!=1:
            return {**base,"message":"Jeg finner ikke én entydig kilde til dette emnet. Skriv navnet på emnet."}
        anchor = matches[0]["id"]
        base["dialogue"] = {"title":title,"connection_mode":"plan" if learning_plan else "related"}
        links = validate_links(semantic_bundle,corpus_id,records) if semantic_bundle is not None else []
        evidence = {}
        def include(rid,quote):
            row = records[rid]
            if not quote or quote not in row["text"]:
                raise ValueError("Connection quote does not match source")
            evidence[(rid,quote)] = {"record_id":rid,"title":row["title"],"kind":row["kind"],"quote":quote,
                "citations":[{"url":c["source"]["url"],"revision":c["source"]["revision"],
                              **({"origin":c["origin"]} if "origin" in c else {})} for c in citations(row)]}
        if learning_plan:
            plan = prerequisites(links,records,anchor,max_depth=4)
            if plan["status"] != "documented_plan":
                return {**base,"message":f"Jeg har ingen entydig, registrert læringsrekkefølge for «{title}».",
                        "knowledge_connections":{"status":plan["status"],"items":[]}}
            # Do not show a partial or unbounded plan.
            if len(plan["sequence"])>10 or len(plan["evidence"])>10:
                return {**base,"message":"Læringsrekkefølgen er større enn denne demoen kan vise.",
                        "knowledge_connections":{"status":"display_limit","items":[]}}
            for edge in plan["evidence"]:
                for ref in edge["evidence"]:
                    include(ref["record_id"],ref["quote"])
            return {**base,"message":"Dette er en registrert læringsrekkefølge i demomaterialet, ikke en fullstendig fagplan.",
                    "knowledge_connections":{"status":"documented_plan","items":[],
                                             "sequence":plan["sequence"]},
                    "evidence":list(evidence.values())}
        hits = neighbors(links,records,anchor,limit=5)["connections"]
        items=[]
        for hit in hits:
            edge=hit["link"]
            items.append({"title":hit["title"],"target_id":hit["target_id"],"relation":edge["relation"],
                          "direction":hit["direction"],"rationale":edge["rationale"],
                          "reviewer":edge["reviewer"],
                          **({"rationale_source_urls":edge["rationale_source_urls"]}
                             if "rationale_source_urls" in edge else {})})
            for ref in edge["evidence"]:
                include(ref["record_id"],ref["quote"])
        if items:
            return {**base,"message":"Her er eksplisitt registrerte forbindelser i demomaterialet. De er ikke nye eller uavhengig bekreftede fakta.",
                    "knowledge_connections":{"status":"reviewed_connections","items":items},
                    "evidence":list(evidence.values())}
        metadata=related(graph,records,anchor,limit=5)["related"]
        for hit in metadata:
            items.append({"title":hit["title"],"target_id":hit["record_id"],"metadata":hit["connections"]})
            include(hit["record_id"],hit["quote"])
        return {**base,"message":("Disse kildene deler registrert fag- eller gjennomgangsmetadata. Det er ikke en verifisert faglig eller årsaksmessig sammenheng."
                                    if items else f"Jeg finner ingen registrerte forbindelser for «{title}» i demomaterialet."),
                "knowledge_connections":{"status":"metadata_only" if items else "no_connections","items":items},
                "evidence":list(evidence.values())}

    def local_source_connections(anchor_id):
        """Navigate exact shared local source provenance. Never use semantic demo links."""
        if not local_retrieval:
            raise ValueError("Local-only source navigation requires local retrieval")
        from knowledge_graph import build_graph, related
        rows,_,_=index_cache.read(root,corpus_id,allow_demo,local_retrieval=True)
        graph,records=build_graph(rows,local_retrieval=True)
        hits=related(graph,records,anchor_id,limit=5,same_source_only=True)
        items=[];evidence=[]
        for hit in hits["related"]:
            items.append({"title":hit["title"],"target_id":hit["record_id"],"metadata":hit["connections"]})
            evidence.append({"record_id":hit["record_id"],"title":hit["title"],"kind":hit["kind"],"quote":hit["quote"],
                "citations":[{"url":c["source"]["url"],"revision":c["source"]["revision"],
                              **({"origin":c["origin"]} if "origin" in c else {})} for c in hit["evidence"]]})
        return {"knowledge_connections":{"status":"same_source_only" if items else "no_connections","items":items},
                "evidence":evidence}

    def pending_local_records():
        from hashlib import sha256
        import re
        from knowledge_graph import build_graph
        from semantic_links import validate_pending_local_links
        if (not isinstance(local_pending_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",local_pending_sha256)):
            raise ValueError("Invalid local proposal digest")
        raw=Path(local_pending_links).read_bytes()
        if len(raw)>2_000_000 or sha256(raw).hexdigest()!=local_pending_sha256:
            raise ValueError("Local proposal digest mismatch")
        rows,_,_=index_cache.read(root,corpus_id,allow_demo,local_retrieval=True)
        _,records=build_graph(rows,local_retrieval=True)
        return records,validate_pending_local_links(json.loads(raw),corpus_id,records)

    if local_pending_links is not None:
        pending_local_records()

    def pending_local_connections(anchor_id):
        from semantic_links import neighbors
        from knowledge import citations
        records,links=pending_local_records()
        hits=neighbors(links,records,anchor_id,limit=5)["connections"]
        items=[];evidence={}
        for hit in hits:
            edge=hit["link"]
            items.append({"title":hit["title"],"target_id":hit["target_id"],
                          "relation":edge["relation"],"direction":hit["direction"],
                          "rationale":edge["rationale"],"rationale_source_urls":edge["rationale_source_urls"],
                          "approved":False})
            rid=hit["target_id"];row=records[rid]
            evidence[rid]={"record_id":rid,"title":row["title"],"kind":row["kind"],"quote":row["text"],
                "citations":[{"url":c["source"]["url"],"revision":c["source"]["revision"],
                              **({"origin":c["origin"]} if "origin" in c else {})} for c in citations(row)]}
        return {"knowledge_connections":{"status":"pending_local_review" if items else "no_connections",
                                         "items":items,"approved":False},
                "evidence":list(evidence.values()),"canonical_write":False,"truth_verified":False}

    def pending_local_comparison(evidence):
        """Return one explicitly proposed relation between two complete audited passages."""
        from knowledge import citations
        if len(evidence)!=2:
            return None
        records,links=pending_local_records()
        ids={hit["record_id"] for hit in evidence}
        if len(ids)!=2 or not ids<=set(records):
            return None
        for hit in evidence:
            row=records[hit["record_id"]]
            expected=[{"url":c["source"]["url"],"revision":c["source"]["revision"],
                       **({"origin":c["origin"]} if "origin" in c else {})} for c in citations(row)]
            if (hit["title"]!=row["title"] or hit["kind"]!=row["kind"]
                    or hit["quote"]!=row["text"] or hit["citations"]!=expected):
                return None
        matches=[link for link in links if {link["from"],link["to"]}==ids]
        # Multiple proposals for the same pair need editorial resolution;
        # do not silently prefer any one rationale or invent a synthesis.
        if len(matches)!=1:
            return None
        link=matches[0]
        update=link.get("evidence_update")
        if update:
            row=records[update["record_id"]]
            third={"record_id":row["id"],"title":row["title"],"kind":row["kind"],"quote":row["text"],
                   "citations":[{"url":c["source"]["url"],"revision":c["source"]["revision"],
                                 **({"origin":c["origin"]} if "origin" in c else {})} for c in citations(row)]}
        return {"status":"pending_local_review","id":link["id"],"relation":link["relation"],
                "rationale":link["rationale"],"rationale_source_urls":link["rationale_source_urls"],
                "evidence":link["evidence"],"approved":False,"truth_verified":False,
                "canonical_write":False,
                **({"investigation":link["investigation"]} if "investigation" in link else {}),
                **({"evidence_assessment":link["evidence_assessment"]} if "evidence_assessment" in link else {}),
                **({"numeric_observations":link["numeric_observations"]} if "numeric_observations" in link else {}),
                **({"evidence_update":{**update,"third_evidence":third}} if update else {})}

    def pending_pair_query(left, right, anchor_id=None):
        from semantic_links import resolve_pending_pair
        records, links = pending_local_records()
        return resolve_pending_pair(records, links, left, right, anchor_id=anchor_id)

    def contrast(evidence):
        """Return only the explicit reviewed contrast for the two audited endpoints."""
        if semantic_bundle is None or len(evidence)!=2:
            return None
        from knowledge_graph import build_graph
        from semantic_links import validate_links
        from knowledge import citations
        rows,_,_=index_cache.read(root,corpus_id,allow_demo)
        _,records=build_graph(rows)
        ids=[hit["record_id"] for hit in evidence]
        if len(set(ids))!=2:
            return None
        # Bind the current complete definitions, not merely titles or metadata.
        for hit in evidence:
            row=records.get(hit["record_id"])
            if row is None or row["title"]!=hit["title"] or row["text"]!=hit["quote"]:
                return None
            expected=[{"url":r["source"]["url"],"revision":r["source"]["revision"],
                       **({"origin":r["origin"]} if "origin" in r else {})} for r in citations(row)]
            if hit["citations"]!=expected:
                return None
        links=validate_links(semantic_bundle,corpus_id,records)
        matches=[edge for edge in links if edge["relation"]=="contrasts_with"
                 and {edge["from"],edge["to"]}==set(ids)]
        if len(matches)!=1:
            return None
        edge,=matches
        refs={r["record_id"]:r for r in edge["evidence"]}
        return {"status":"reviewed_demo_contrast","link_id":edge["id"],
                "relation":edge["relation"],"rationale":edge["rationale"],"reviewer":edge["reviewer"],
                **({"rationale_source_urls":edge["rationale_source_urls"]}
                   if "rationale_source_urls" in edge else {}),
                "evidence":[{"record_id":rid,"start":refs[rid]["start"],"end":refs[rid]["end"],
                             "quote":refs[rid]["quote"],"text_sha256":refs[rid]["text_sha256"]}
                            for rid in ids],"truth_verified":False}

    sessions=MemorySessions()
    def clear_memory():
        for _,memory in sessions.sessions.values():
            memory.clear()
        sessions.sessions.clear()
        sessions.focus.clear()
    browser_login=BrowserLogin(beta_access,clear_memory) if beta_access is not None else None

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def log_message(self,*args):
            # Do not persist user questions or request metadata.
            pass

        def send(self,status,data,ctype,*,login_page=False,extra=()):
            self.send_response(status)
            self.send_header("Content-Type",ctype)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            # Native form POST needs the real same-origin Origin header.
            # no-referrer can serialize Origin as null on a navigation POST.
            self.send_header("Referrer-Policy","same-origin" if login_page else "no-referrer")
            if beta_access is not None and status==401:
                self.send_header("WWW-Authenticate",CHALLENGE)
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'self'; "
                             "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action "+
                             ("'self'" if login_page else "'none'"))
            for k,v in extra:
                self.send_header(k,v)
            self.end_headers()
            self.wfile.write(data)

        def reply(self,status,payload):
            self.send(status,json.dumps(payload,ensure_ascii=False).encode("utf-8"),
                      "application/json; charset=utf-8")

        def trusted(self):
            port=self.server.server_port
            hosts={f"127.0.0.1:{port}",f"localhost:{port}"}
            host=self.headers.get("Host")
            origin=self.headers.get("Origin")
            return host in hosts and (origin is None or origin==f"http://{host}")

        def authorize(self):
            if beta_access is None:
                if self.trusted():
                    return True
                self.reply(403,{"error":"Kun lokal tilgang."})
                return False
            if not beta_access.permitted_origin(self.headers,self.command):
                self.reply(403,{"error":"Privat tilgang kreves."})
                return False
            cookie_ok=browser_login.authorized(self.headers)
            if not cookie_ok and not beta_access.authenticated(self.headers):
                self.reply(401,{"error":"Privat tilgang kreves."})
                return False
            return True

        def do_GET(self):
            if browser_login is not None and self.path=="/login":
                browser_login.expire()
                if not beta_access.permitted_origin(self.headers,self.command):
                    return self.reply(403,{"error":"Privat tilgang kreves."})
                return self.send(200,LOGIN_HTML.encode("utf-8"),"text/html; charset=utf-8",login_page=True)
            if not self.authorize():
                return
            if self.path=="/api/info":
                return self.reply(200,{"mode":mode,"dialogue_enabled":dialogue_enabled,"draft_available":predict is not None,
                                       "corpus_id":corpus_id,"insight_demo_available":insight_preview is not None,
                                       "reading_demo_available":reading_demo,
                                       "access_mode":"private_beta" if beta_access is not None else "local_alpha",
                                       "browser_session":bool(browser_login and browser_login.authorized(self.headers))})
            if self.path not in ASSETS:
                return self.reply(404,{"error":"Siden finnes ikke."})
            name,ctype=ASSETS[self.path]
            self.send(200,(STATIC/name).read_bytes(),ctype)

        def do_POST(self):
            if browser_login is not None and self.path in ("/login","/api/logout"):
                if not beta_access.permitted_origin(self.headers,self.command):
                    return self.reply(403,{"error":"Privat tilgang kreves."})
                if self.path=="/api/logout":
                    if (self.headers.get_all("X-AHA-Request",[])!=["1"] or
                            not browser_login.authorized(self.headers)):
                        return self.reply(403,{"error":"Privat nettleserøkt kreves."})
                    browser_login.revoke()
                    return self.send(200,b'{"status":"logged_out"}',"application/json",
                                     extra=(("Set-Cookie",browser_login.cookie("",0)),))
                try:
                    from urllib.parse import parse_qs
                    lengths=self.headers.get_all("Content-Length",[])
                    if (self.headers.get_content_type()!="application/x-www-form-urlencoded"
                            or self.headers.get("Transfer-Encoding") or len(lengths)!=1):
                        raise ValueError("Invalid login form")
                    size=int(lengths[0])
                    if not 1<=size<=1024:
                        raise ValueError("Invalid login size")
                    fields=parse_qs(self.rfile.read(size).decode("ascii"),strict_parsing=True,
                                    max_num_fields=2,keep_blank_values=True)
                    if set(fields)!={"username","password"} or any(len(v)!=1 for v in fields.values()):
                        raise ValueError("Invalid login fields")
                    cookie=browser_login.login(fields["username"][0],fields["password"][0])
                except (ValueError,UnicodeError):
                    cookie=None
                if cookie is None:
                    return self.reply(403,{"error":"Innlogging mislyktes. Gå tilbake til /login."})
                return self.send(303,b"","text/plain",extra=(("Location","/"),("Set-Cookie",cookie)))
            if not self.authorize():
                return
            if self.headers.get_all("X-AHA-Request",[])!=["1"]:
                return self.reply(403,{"error":"Kun lokal tilgang."})
            if self.path not in ("/api/ask","/api/memory","/api/insight-demo","/api/reading-demo"):
                return self.reply(404,{"error":"Siden finnes ikke."})
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                return self.reply(415,{"error":"JSON kreves."})
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 1<=size<=MAX_BODY:
                    return self.reply(413,{"error":"For stor eller tom forespørsel."})
                data=json.loads(self.rfile.read(size))
                if self.path=="/api/reading-demo":
                    if not reading_demo:
                        return self.reply(404,{"error":"Leselab er ikke aktivert."})
                    return self.reply(200,read(data))
                if self.path=="/api/insight-demo":
                    if isinstance(data,dict) and data.get("action")=="knowledge-encounter":
                        if insight_preview is None:
                            return self.reply(404,{"error":"Innsiktsdemo er ikke aktivert."})
                        if set(data)!={"action","source_id"}:
                            raise ValueError("Invalid source event")
                        try:
                            return self.reply(200,encounter_dialectical(insight_demo_root,data["source_id"]))
                        except ValueError:
                            raise
                        except Exception:
                            return self.reply(503,{"error":"Kildehendelsen kunne ikke behandles."})
                    if isinstance(data,dict) and data.get("action")=="dialectical-reflect":
                        if insight_preview is None:
                            return self.reply(404,{"error":"Innsiktsdemo er ikke aktivert."})
                        if set(data)!={"action","reflection"} or not isinstance(data["reflection"],dict):
                            raise ValueError("Invalid reflection request")
                        try:
                            return self.reply(200,reflect_dialectical(insight_demo_root,data["reflection"]))
                        except ValueError:
                            raise
                        except Exception:
                            return self.reply(503,{"error":"Refleksjonen kunne ikke behandles."})
                    if data not in ({"action":"preview"},{"action":"dialectical-preview"}):
                        raise ValueError("Fixed synthetic preview only")
                    if insight_preview is None:
                        return self.reply(404,{"error":"Innsiktsdemo er ikke aktivert."})
                    if data=={"action":"dialectical-preview"}:
                        try:
                            return self.reply(200,load_dialectical_preview(insight_demo_root))
                        except Exception:
                            return self.reply(503,{"error":"Innsiktsforslaget er utilgjengelig."})
                    return self.reply(200,insight_preview)
                if self.path=="/api/memory":
                    return self.reply(200,sessions.operate(data))
                # Memory answers are an explicit, mutually exclusive route.
                # No retrieval, model inference or fallback runs on this path.
                if isinstance(data,dict) and "memory_followup" in data:
                    if set(data)!={"memory_followup"}:
                        raise ValueError("Memory follow-up must be separate")
                    return self.reply(200,sessions.followup(data["memory_followup"]))
                if isinstance(data,dict) and "memory_query" in data:
                    if set(data)!={"memory_query"}:
                        raise ValueError("Memory and knowledge requests must be separate")
                    return self.reply(200,sessions.answer(data["memory_query"]))
                dialogue=None
                if dialogue_enabled and isinstance(data,dict) and "dialogue" in data:
                    dialogue=data.pop("dialogue")
                    if not isinstance(dialogue,dict):
                        raise ValueError()
                if not isinstance(data,dict) or set(data)-{"question","draft","topic"}:
                    raise ValueError()
                question=data.get("question")
                draft=data.get("draft",False)
                topic=data.get("topic")
                if (not isinstance(question,str) or not question.strip() or len(question)>2000
                        or type(draft) is not bool or (draft and predict is None)):
                    raise ValueError()
                topic_terms(topic)
                intent=classify(question,draft)
                if intent["route"] not in ("knowledge","knowledge_with_draft"):
                    return self.reply(200,guidance(intent))
            except (ValueError,UnicodeError):
                return self.reply(400,{"error":"Ugyldig forespørsel eller manglende bekreftelse."})
            try:
                def search(query,scope):
                    return ask(root,corpus_id,query,allow_demo,
                               predict=predict if draft else None,token_budget=budget,topic=scope,
                               index_cache=index_cache,local_retrieval=local_retrieval)
                selected=None
                natural_pair=None
                if local_retrieval and local_pending_links is not None and not topic:
                    from numeric_query import comparison_intent,linked_comparison
                    if comparison_intent(question) is not None:
                        records,links=pending_local_records()
                        natural_pair=linked_comparison(question,links)
                        if natural_pair:
                            # Preserve any independently verified answer. For a
                            # numeric question with two exact linked sources,
                            # use the existing comparison and follow-up path.
                            baseline=search(question,topic)
                            if baseline.get("status") in ("grounded_answer","grounded_conflict","grounded_scoped_reports"):
                                natural_pair=None
                            elif baseline.get("status")=="grounded_comparison" and {h["record_id"] for h in baseline.get("evidence",[])}!=set(natural_pair["record_ids"]):
                                natural_pair=None
                        if natural_pair:
                            from academy_dialogue import respond
                            titles=[records[r]["title"] for r in natural_pair["base_record_ids"]]
                            exact="Sammenlign «"+titles[0]+"» og «"+titles[1]+"»"
                            def compare_replay(q,ctx):
                                return respond(q,ctx,None,False,None,None,search,source_only=True,local_pending_comparison=pending_local_comparison)
                            pair=compare_replay(exact,{})
                            proposal=pair.get("pending_comparison",{})
                            if (pair.get("status")!="grounded_comparison" or proposal.get("id")!=natural_pair["link_id"]
                                    or {h["record_id"] for h in pair.get("evidence",[])}!=set(natural_pair["base_record_ids"])):
                                natural_pair=None
                            else:
                                ctx=pair["dialogue"]
                                if natural_pair["requires_third"]:
                                    from academy_dialogue import fingerprint
                                    update=compare_replay("Hva endrer den tredje kilden?",ctx)
                                    hits={h["record_id"]:h for h in update.get("evidence",[])}
                                    if not set(natural_pair["record_ids"])<=set(hits) or len(hits)!=3:
                                        natural_pair=None
                                    else:
                                        ctx=update["dialogue"]
                                        ctx={"comparison_context":{**ctx["comparison_context"],
                                            "selected_observation_ids":natural_pair["record_ids"],
                                            "selected_source_sha256":[fingerprint(hits[r]) for r in natural_pair["record_ids"]]}}
                                computed=compare_replay("Regn ut forskjellen mellom kildene",ctx) if natural_pair else {}
                                data=computed.get("pending_numeric_comparison",{})
                                if len(data.get("pairs",[]))!=1 or data.get("approved") is not False:
                                    natural_pair=None
                                else:
                                    p=data["pairs"][0]
                                    observations={o["record_id"]:o for o in data["observations"]}
                                    first,second=observations[p["from"]],observations[p["to"]]
                                    prefix=natural_pair["intent"].get("conditional") or ""
                                    if p["comparable"]:
                                        from decimal import Decimal
                                        d=Decimal(p["signed_difference"])
                                        bigger=second if d>0 else first
                                        delta=("omtrent " if p["approximate"] else "")+p["absolute_difference"].replace(".",",")+" "+p["unit_label"]
                                        relation=("De to rapporterte punktverdiene er like." if d==0 else
                                                  f"«{bigger['title']}» har den høyeste rapporterte verdien. Forskjellen er {delta}.")
                                        limit=("Det viser en forskjell mellom tabellene, ikke i seg selv en fysisk endring i areal." if first["unit"]=="square_kilometer" else
                                               "Dette er ulike fremskrivinger, ikke en observert fremtidig befolkningsendring." if first["kind"]=="projection" else
                                               "Dette er forskjellen mellom oppgitte punktverdier, ikke en konklusjon om metode, signifikans eller årsak.")
                                        message=f"{prefix}«{first['title']}» oppgir {first['span']}; «{second['title']}» oppgir {second['span']}. {relation} {limit}"
                                    else:
                                        message=f"{prefix}Kildene oppgir {first['span']} og {second['span']}, men med ulikt sammenligningsgrunnlag. Jeg kan ikke beregne en sammenlignbar differanse."
                                    result={**computed,"question":question,"message":message+" Talltolkningen avventer uavhengig faglig godkjenning.","pending_numeric_query":natural_pair}
                if not natural_pair and local_retrieval and local_pending_links is not None:
                    from numeric_query import identify,observation
                    if identify(question) is not None:
                        records,links=pending_local_records()
                        selected=observation(question,links)
                        if selected:
                            o=selected["observation"];row=records[o["record_id"]]
                            if topic and topic.casefold()!=row["title"].casefold():selected=None
                if selected:
                    # Do not displace a normal verified answer or explicit comparison.
                    baseline=search(question,topic)
                    if baseline.get("status") in ("grounded_answer","grounded_comparison","grounded_conflict","grounded_scoped_reports"):selected=None
                if selected:
                    from academy_dialogue import _grounded_context
                    scoped="Forklar "+row["title"]
                    replay=search(scoped,None);hits=replay.get("evidence",[])
                    bound=_grounded_context(scoped,replay)
                    if not bound or len(hits)!=1 or hits[0]["record_id"]!=o["record_id"] or o["statement"] not in hits[0]["quote"]:
                        selected=None
                    else:
                        label="Omtrent " if o["precision"]=="rounded" else ""
                        limit=("Verdien gjelder det spesifiserte kartgrunnlaget, ikke alene en fysisk endring i landarealet." if o["unit"]=="square_kilometer" else "Det er en fremskriving under de oppgitte forutsetningene, ikke det fremtidige observerte folketallet." if o["kind"]=="projection" else
                               "Det er en kildeavgrenset punktverdi, ikke bevis for at anslaget er entydig eller uten usikkerhet.")
                        result=dict(status="dialogue",question=question,answer=None,evidence=hits,
                            message=f"{selected['intent'].get('conditional') or ''}«{row['title']}» oppgir {label.lower()}{o['span']}. Tallet gjelder {o['target']}. Målegrunnlag: {o['reference']}. Metode: {o['method']} ({o['version']}). {limit} Talltolkningen avventer uavhengig faglig godkjenning.",
                            answer_audit={**replay["answer_audit"],"kind":"source_observation"},
                            dialogue={"title":row["title"],"grounded_context":bound},pending_numeric_observation=selected,
                            canonical_write=False,truth_verified=False)
                if natural_pair or selected:
                    pass
                elif dialogue is None:
                    result=search(question,topic)
                else:
                    from academy_dialogue import respond, DialogueError
                    try:
                        result=respond(question,dialogue,topic,draft,predict,budget,search,connections=None if local_retrieval else connections,contrast=None if local_retrieval else contrast,
                                       insight=(lambda mode,follow: conversation_preview(insight_demo_root,insight_preview,mode,follow))
                                       if insight_preview is not None else None,source_only=local_retrieval,
                                       local_source_connections=local_source_connections if local_retrieval else None,
                                       local_pending_connections=pending_local_connections if local_pending_links is not None else None,
                                       local_pending_comparison=pending_local_comparison if local_pending_links is not None else None,
                                       local_pending_pair_query=pending_pair_query if local_pending_links is not None else None)
                    except DialogueError:
                        return self.reply(400,{"error":"Ugyldig samtalekontekst. Tøm samtalen."})
            except Exception:
                # Do not expose filesystem paths, raw source data or stack traces.
                return self.reply(503,{"error":"Kunnskapsmotoren kunne ikke behandle spørsmålet."})
            self.reply(200,{**result,"intent":intent})

    return HTTPServer(("127.0.0.1",port),Handler)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("corpus",type=Path)
    p.add_argument("corpus_id")
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--allow-demo",action="store_true")
    p.add_argument("--local-retrieval",action="store_true",help="Explicit local source-only index; no model or demo")
    p.add_argument("--checkpoint",type=Path)
    p.add_argument("--tokenizer",type=Path)
    p.add_argument("--insight-demo-root",type=Path,help="Pinned AHA-EchoNet checkout; synthetic preview only")
    p.add_argument("--semantic-demo-bundle",type=Path,help="Explicit pinned local synthetic semantic link bundle")
    p.add_argument("--local-pending-links",type=Path,help="Explicit unapproved local editorial proposals")
    p.add_argument("--local-pending-sha256",help="Exact SHA-256 of the local pending proposal file")
    p.add_argument("--reading-demo",action="store_true",help="Enable bounded synthetic reading lab")
    p.add_argument("--private-beta-config",type=Path,help="Opt-in synthetic-only access behind a private HTTPS proxy")
    a=p.parse_args()
    try:
        beta_access=PrivateBetaAccess.load(a.private_beta_config) if a.private_beta_config else None
    except Exception:
        p.error("Invalid private beta configuration")
    if bool(a.checkpoint)!=bool(a.tokenizer):
        p.error("Supply both model files or neither")
    if a.local_retrieval and (a.allow_demo or a.checkpoint or a.tokenizer or a.insight_demo_root or a.semantic_demo_bundle or a.reading_demo or a.private_beta_config):
        p.error("Local retrieval cannot use model, demo, or remote beta")
    predict=budget=None
    if a.checkpoint:
        import torch
        from generate import open_model,generate
        torch.set_num_threads(2)
        model,tok,meta=open_model(a.checkpoint,a.tokenizer)
        if meta["corpus_id"]!=a.corpus_id or (meta["mode"]!="reviewed" and not a.allow_demo):
            p.error("Model and corpus mismatch or demo opt-in missing")
        budget=lambda prompt:1+len(tok.encode(prompt))+16<=model.config["block"]
        predict=lambda prompt:generate(model,tok,prompt,count=16,temperature=0)
    with make_server(a.corpus,a.corpus_id,a.allow_demo,a.port,predict,budget,a.insight_demo_root,a.reading_demo,beta_access=beta_access,semantic_demo_bundle=a.semantic_demo_bundle,local_retrieval=a.local_retrieval,
                     local_pending_links=a.local_pending_links,local_pending_sha256=a.local_pending_sha256) as server:
        print(f"AHA AI: http://127.0.0.1:{server.server_port}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
