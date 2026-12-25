"""Build a public-safe static demo from the fixed synthetic fixture only."""
import argparse
import base64
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from aha_assistant import load_index, STOP
from freeze_corpus import freeze
from knowledge import tokens
from knowledge_graph import build_graph, sha
from semantic_links import validate_links
from study_reasoning import prerequisites
from role_auto import answer_unmarked
from role_evidence import FORM, parse_question
from role_find import topic_description_query, topic_description_candidate, topic_description_answer, language_query, language_candidate, generic_definition_query, extract_answer, COMPARISON_PREFIXES, TOPIC_PRONOUNS

HERE=Path(__file__).resolve().parent
DEMO=HERE.parents[1]/"knowledge"/"examples"/"demo.jsonl"
ROLE_DEMO=DEMO.with_name("static-role-demo.jsonl")
STUDY_DEMO=DEMO.with_name("static-study-demo.jsonl")


def source_routes(rows):
    # Evaluate the same source rules at build time. The browser only combines
    # outcomes and scopes titles; it does not implement a second grammar.
    questions,outcomes = {},{}
    vocab = {r["id"]:tokens(r["text"]) for r in rows}
    for form in sorted(FORM):
        for negative in (""," ikke"):
            for question in (f"hvem {form}{negative}?",f"hva {form} noen{negative}?"):
                role,predicate,negated = parse_question(question)
                key = f"{role}:{predicate}:{int(negated)}"
                questions[question]=key
                if key in outcomes:
                    continue
                spellings={k for k,v in FORM.items() if v==predicate}
                by_record={}
                for row in rows:
                    if not spellings & vocab[row["id"]]:
                        continue
                    result=answer_unmarked(row["text"],question)
                    by_record[row["id"]]={k:result[k] for k in
                                           ("status","answer","quote","reason") if k in result}
                outcomes[key]=by_record
    # Exact topic descriptions are derived from the same verified extraction
    # at build time. The browser does not reimplement the source grammar.
    for title in sorted({r["title"].casefold() for r in rows if r["kind"] in ("subject","writing")}):
        for phrase in ("hva er","forklar","kan du forklare","fortell om","kan du fortelle om","hva vet vi om"):
            for spelling in (title,f"«{title}»"):
                for ending in ("","?"):
                    q=f"{phrase} {spelling}{ending}"
                    # Explicit lexical requests take priority even when a
                    # subject happens to have the same prefixed title.
                    if language_query(q):
                        continue
                    term=topic_description_query(q)
                    if not term:
                        continue
                    key=f"topic:{term}"
                    questions[q]=key
                    if key not in outcomes:
                        outcomes[key]={r["id"]:topic_description_answer(r,term) for r in rows
                                       if topic_description_candidate(r,term)}
    # Dictionary definitions use the same literal Python extractor. Do not
    # replace an existing exact subject description with a lexical definition.
    for title in sorted({r["title"].casefold() for r in rows if r["kind"]=="language"}):
        if not any(language_candidate(r,("definition",title,None)) for r in rows):
            continue
        for phrase in ("hva betyr","hva betyr ordet","hva er ordet","hva er",
                       "hva betyr uttrykket","hva er uttrykket","hva betyr ordtaket","hva er ordtaket"):
            for spelling in (title,f"«{title}»"):
                for ending in ("","?"):
                    q=f"{phrase} {spelling}{ending}"
                    if q in questions:
                        continue
                    query=language_query(q) or generic_definition_query(q)
                    if not query or query!=("definition",title,None):
                        # A prefix inside the stored title can be interpreted
                        # as query syntax. Never bind such a query to the
                        # wrong record; the explicitly quoted form still works.
                        continue
                    if phrase=="hva er" and any(topic_description_candidate(r,title) for r in rows):
                        continue
                    key=f"definition:{title}"
                    questions[q]=key
                    if key not in outcomes:
                        outcomes[key]={r["id"]:extract_answer(r,q) for r in rows if language_candidate(r,query)}
    return {"questions":questions,"outcomes":outcomes,"comparison_prefixes":COMPARISON_PREFIXES,"comparison_pronouns":sorted(TOPIC_PRONOUNS)}


def study_demo(rows,corpus_id):
    """A fixed synthetic example; run the same Python rules before export."""
    _,records=build_graph(rows)
    def ref(key):
        text=records[key]["text"]
        return {"record_id":key,"start":0,"end":len(text),"quote":text,
                "text_sha256":sha(text.encode("utf-8"))}
    links=[]
    for key in ("demo-study-light","demo-study-water"):
        links.append({"id":"study-"+key,"from":key,"to":"demo-4",
                      "relation":"prerequisite_for","approved":True,
                      "reviewer":"Synthetic demo fixture only",
                      "rationale":"Pedagogisk eksempel: grunnbegrepet brukes i forklaringen av fotosyntese.",
                      "evidence":[ref(key),ref("demo-4")]})
    bundle={"format":"aha-semantic-links-v1","corpus_id":corpus_id,"links":links}
    approved=validate_links(bundle,corpus_id,records)
    result=prerequisites(approved,records,"demo-4")
    if result["status"]!="documented_plan":
        raise ValueError("Synthetic study plan unavailable")
    # Only demo source IDs and exact excerpts; no reviewer or private metadata.
    return {"target_id":"demo-4","status":result["status"],"sequence":result["sequence"],
            "evidence":[{"id":e["id"],"from":e["from"],"to":e["to"],
                         "relation":e["relation"],
                         "excerpts":[{"record_id":r["record_id"],"quote":r["quote"]}
                                     for r in e["evidence"]]} for e in result["evidence"]]}


def build(out):
    out=Path(out)
    if out.exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/"corpus"
        report=freeze([DEMO,ROLE_DEMO,STUDY_DEMO],root,demo=True)
        rows,mode=load_index(root,report["corpus_id"],True)
        if mode!="demo" or any(
            not r["id"].startswith("demo-") or
            urlparse(r["source"]["url"]).hostname!="example.invalid"
            or r["split"]!="train" or r["kind"]=="quiz"
            for r in rows):
            raise ValueError("Only synthetic demo retrieval rows may be exported")
        # No exam data, model weights, source credentials or production corpus.
        data={"mode":"demo","corpus_id":report["corpus_id"],
              "stopwords":sorted(STOP),
              "routes":source_routes(rows),
              "study":study_demo(rows,report["corpus_id"]),
              "rows":[{**{k:r[k] for k in ("id","title","kind","text")},
                       "revision":r["source"]["revision"]} for r in rows]}
        out.mkdir(parents=True,exist_ok=False)
        for name in ("index.html","app.js","search.js","style.css"):
            shutil.copyfile(HERE/"static_demo"/name,out/name)
        payload=json.dumps(data,ensure_ascii=True).replace("<","\\u003c")
        (out/"data.js").write_text("globalThis.AHA_DEMO = "+payload+";\n",encoding="utf-8")
        (out/".nojekyll").touch()
        return {"mode":"demo","records":len(rows),"corpus_id":report["corpus_id"]}


def build_single_file(site, output):
    """Package the source-only demo, without model files or network requests."""
    site,output=Path(site),Path(output)
    page=(site/"index.html").read_text(encoding="utf-8")
    style=(site/"style.css").read_text(encoding="utf-8")
    scripts=[]
    for name in ("data.js","search.js","app.js"):
        text=(site/name).read_text(encoding="utf-8")
        tag=f'<script src="./{name}" defer></script>'
        if page.count(tag)!=1:
            raise ValueError("Unexpected static demo script layout")
        if "</script" in text.lower():
            raise ValueError("Unsafe inline script terminator")
        scripts.append(text)
        page=page.replace(tag,"")
    if "<script" in page or page.count('<link rel="stylesheet" href="./style.css">')!=1:
        raise ValueError("The single-file export expects a source-only demo")
    if "</style" in style.lower():
        raise ValueError("Unsafe inline style terminator")
    def digest(text):
        return "'sha256-"+base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")+"'"
    page=page.replace('<link rel="stylesheet" href="./style.css">',"<style>"+style+"</style>")
    page=page.replace("script-src 'self'; style-src 'self'",
                      "script-src "+" ".join(map(digest,scripts))+"; style-src "+digest(style))
    page=page.replace("</body>","".join("<script>"+text+"</script>\n" for text in scripts)+"</body>")
    with output.open("x",encoding="utf-8") as f:
        f.write(page)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--single-file",type=Path,help="also export the source-only demo as one HTML file")
    args=p.parse_args()
    report=build(args.out)
    if args.single_file:
        build_single_file(args.out,args.single_file)
        report["single_file"]=str(args.single_file)
    print(json.dumps(report,indent=2))
