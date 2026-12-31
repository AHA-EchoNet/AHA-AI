"""Build one offline HTML file with per-tensor 8-bit model weights."""
import base64
import json
from pathlib import Path
import sys
import numpy as np
from chat10 import load
from dialogue import VOCAB,NAMES,CITIES,JOBS


def quantize(model):
    data = {}
    for k,w in model.p.items():
        scale = float(abs(w).max())/127 or 1.
        codes = np.clip(np.rint(w/scale),-127,127)
        data[k] = [scale,base64.b64encode((codes+128).astype('uint8').tobytes()).decode()]
        w[:] = codes*scale
    return data


def export(path,out,focus):
    root = Path(__file__).parent
    html = (root/'index.template').read_text().replace('__ENGINE__',(root/'inference.js').read_text())
    model = load(path,focus)
    for key,value in dict(VOCAB=VOCAB,NAMES=NAMES,CITIES=CITIES,JOBS=JOBS,
                          FOCUS=focus,WEIGHTS=quantize(model)).items():
        html = html.replace('__'+key+'__',json.dumps(value,ensure_ascii=False))
    Path(out).write_text(html)


if __name__=="__main__":
    export(sys.argv[1],sys.argv[2],"--focus" in sys.argv)
