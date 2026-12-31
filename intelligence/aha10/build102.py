import sys
from pathlib import Path
from places102 import enable
from export10 import export

if __name__=="__main__":
    enable()
    path = Path(sys.argv[2])
    export(sys.argv[1],path,True)
    root = Path(__file__).parent
    html = path.read_text().split('form.onsubmit=event=>')[0]
    html = html.replace("10.0","10.2").replace("1 275 200","1 300 800")
    html = html.replace("output.length===8","output.length===11").replace("ids.length>55","ids.length>52")
    html = html.replace("Ved én oppfølging får modellen også forrige spørsmål.",
        "Appen husker siste navn og tema ved oppfølging. Årstallene gjelder åpningen av byggene. Sjekk svarene mot kildene.")
    html = html.replace("Ingenting sendes ut av nettleseren.","Modellen kjører lokalt. Kildelenker åpner eksterne nettsteder.")
    html = html.replace('<div id="chips">','<small id="context" aria-live="polite"></small><div id="chips">')
    html = html.replace("let previous='';","").replace("previous='';","remember(null);")
    html = html.replace("names.includes(w)).at(-1)","(names.includes(w)||siteNames.includes(w))).at(-1)")
    html = html.replace('</h1>','</h1><nav><button id="places">Kulturbygg</button> <button id="persons">Personer</button></nav>')
    html = html.replace('</style>','button[aria-pressed=true]{background:#8df4d3;color:#062520}a{color:#8df4d3;margin-right:14px}#links{margin-bottom:14px}#source{margin-bottom:7px}</style>')
    html = html.replace('<div id="chat"','<div id="links"></div><div id="chat"')
    js = (root/'follow101.js').read_text().rsplit('refresh();',1)[0]
    js = js.replace('turn=resolveQuestion(q)','turn=historyMode?siteQuestion(q):resolveQuestion(q)')
    js = js.replace("const answer=words.map", "if(historyMode&&!supported(words,turn.person))throw Error('Svaret stemte ikke med kilden. Se teksten over.');const answer=words.map")
    path.write_text(html+js+(root/'history102.js').read_text()+'</script></html>')
