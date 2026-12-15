"""Synthetic Norwegian source framing. No external fact verification."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

LABELS = ("direct","attributed","uncertain","denied","document_claim")
TRAIN = """regnet flommen
frosten rørbruddet
vinden skaden
lynnedslaget brannen
lekkasjen oversvømmelsen
kortslutningen strømbruddet
varmen tørken
snøfallet stengingen
uværet forsinkelsen
isen ulykken
skredet evakueringen
røyken alarmen""".splitlines()
TEST = ["streiken produksjonsfallet","fusjonen nedbemanningen",
        "reformen omorganiseringen","renteøkningen salgsnedgangen"]
FORMS = [
    ["X utløste Y","Y skyldtes X","X førte til Y","Y ble forårsaket av X"],
    ["Ifølge vitnet utløste X Y","Naboen hevder at Y skyldtes X",
     "Lederen sier at X førte til Y","En ansatt mener at X forårsaket Y"],
    ["X kan ha utløst Y","Y skyldtes kanskje X","Muligens førte X til Y",
     "Det er usikkert om X forårsaket Y"],
    ["X utløste ikke Y","Y skyldtes ikke X","X førte ikke til Y",
     "Det var ikke X som forårsaket Y"],
    ["Rapporten dokumenterer at X utløste Y","Loggen viser at Y skyldtes X",
     "Målingene bekrefter at X førte til Y","Analysen påviser at X forårsaket Y"]]
NOVEL = [
    ["X var årsaken til Y","Y kom som følge av X"],
    ["En rådgiver hevder at X lå bak Y","Etter direktørens syn skyldtes Y X"],
    ["X er en mulig forklaring på Y","Det kan tenkes at Y skyldtes X"],
    ["Y var ikke en følge av X","X som årsak til Y er utelukket"],
    ["Granskingen viser at X lå bak Y","Sammenhengen mellom X og Y er dokumentert i arkivet"]]


def bank(topics,forms):
    for pair in topics:
        x,y = pair.split()
        for label,group in enumerate(forms):
            for template in group:
                yield template.replace("X",x).replace("Y",y).capitalize()+".",label


def compare(X,y,n,m):
    X = np.asarray(X,dtype=float)
    X /= np.linalg.norm(X,axis=1,keepdims=True).clip(1e-10)
    z = X[:n]
    W = z.T @ np.linalg.solve(z@z.T+0.01*np.eye(n), np.eye(len(LABELS))[y[:n]])
    pred = (X@W).argmax(1)
    result = {}
    for key,s in (("topics",slice(n,n+m)),("both",slice(n+m,None))):
        matrix = np.zeros((5,5),int)
        np.add.at(matrix,(y[s],pred[s]),1)
        result[key] = dict(correct=int(matrix.trace()),matrix=matrix.tolist())
    return result


def run(root):
    from aha_tokenizer import load
    from reference72 import read_weights,forward,study
    here = Path(__file__).parent
    file = root/"tok.json"
    if hashlib.sha256(file.read_bytes()).hexdigest()!=json.loads((here/"lengths71.json").read_text())["tokenizer"]:
        raise ValueError("tokenizer")
    tok,_ = load(file)
    train = list(bank(TRAIN,FORMS))
    known = list(bank(TEST,FORMS))
    novel = list(bank(TEST,NOVEL))
    texts,labels = zip(*(train+known+novel))
    args = np.array(labels),len(train),len(known)
    grams = [{s[i:i+3] for i in range(len(s)-2)} for s in map(str.casefold,texts)]
    vocab = sorted(set.union(*grams[:len(train)]))
    results = dict(labels=LABELS,sizes=list(map(len,(train,known,novel))),
                   trigrams=compare([[g in row for g in vocab] for row in grams],*args))
    for seed,info in json.loads((here/"results72.json").read_text())["seeds"].items():
        w = read_weights(root/seed/"micro-best.pt",info["sha256"])
        states = []
        for s in texts:
            seq,start = study.encode(tok,s)[0]
            h = forward(w,w[1].reshape(128,128),seq[:start],features=True)
            states.append(h.mean(0))
        results[seed] = compare(states,*args)
    return results


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2))
