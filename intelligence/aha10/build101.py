"""Render the extended standalone demo using the original shell."""
import sys
from pathlib import Path
from expand101 import enable
from export10 import export

if __name__=="__main__":
    enable()
    path = Path(sys.argv[2])
    export(sys.argv[1],path,True)
    html = path.read_text().split('form.onsubmit=event=>')[0]
    html = html.replace("10.0","10.1").replace("1 275 200","1 288 320")
    html = html.replace("Ved én oppfølging får modellen også forrige spørsmål.",
        "Programmet husker siste navn og tema og setter sammen et kort spørsmål ved hver oppfølging.")
    html = html.replace('<div id="chips">','<small id="context" aria-live="polite"></small><div id="chips">')
    html = html.replace("let previous='';","").replace("previous='';","remember(null);")
    html = html.replace("og følg opp med «Og '+cap(d)+'?»","og følg opp med «Og '+cap(d)+'?» og «Og yrket?»")
    path.write_text(html+Path(__file__).with_name('follow101.js').read_text()+'</script></html>')
