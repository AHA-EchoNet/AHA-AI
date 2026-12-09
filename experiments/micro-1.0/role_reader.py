"""A locally trained extractive role reader for annotated synthetic Bokmål scenes.

This is not the free-text generator. Candidate spans are supplied and the
reader selects one of them, returning its original surface text.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import re
import sys

import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "knowledge"))
from aha_tokenizer import BOS, EOS, PAD, Tokenizer, learn
from role_evidence import source_answer

TAG = re.compile(r"\[([po]):([^\[\]]+)\]")
LEXEME = re.compile(r"[^\W\d_]+|[^\s]", re.UNICODE)
FORMAT = "aha-role-reader-v1"
VERBS = ("flyttet", "fant", "tok", "løftet", "mistet", "hentet", "bar", "så")
SPLITS = {
    "train": (
        ("Ada","Nora","Emil","Mina","Ida","Bo","Lea","Oda"),
        ("boken","vesken","esken","posen","koppen","sekken","hatten","flasken"),
        ("{p} {v}{n} {o}", "{o} {v} {p}{n}", "Da {v} {p}{n} {o}"),
    ),
    "validation": (
        ("Iben","Ask","Ylva","Vetle","Kaja","Even","Silje","Vera"),
        ("skålen","lappen","plakaten","kortet","kurven","kniven","nøkkelen","dokken"),
        ("{p} {v}{n} {o} i går", "Om morgenen {v} {p}{n} {o}"),
    ),
    "test": (
        ("Runa","Emrik","Tiril","Sondre","Alva","Mikkel","Synne","Olav"),
        ("kartet","kompasset","kruset","bollen","tegningen","heftet","blyanten","glasset"),
        ("{o} {v} {p}{n} før pausen", "Senere {v} {p}{n} {o}"),
    ),
}


@dataclass(frozen=True)
class Example:
    group: str
    kind: str
    role: str
    scene: str
    question: str
    target: int


def make_examples(split, count):
    if count < 4 or count % 4:
        raise ValueError("Use a positive multiple of four scene pairs")
    names, objects, patterns = SPLITS[split]
    rng = random.Random({"train": 91, "validation": 92, "test": 93}[split])
    result = []
    for i in range(count):
        role = "p" if i % 2 == 0 else "o"
        kind = "action" if i % 4 < 2 else "negation"
        a, b = rng.sample(VERBS, 2)
        people = rng.sample(names, 2)
        items = rng.sample(objects, 2)
        patterns_here = [rng.choice(patterns), rng.choice(patterns)]
        def question(verb):
            return f"Hvem {verb}?" if role == "p" else f"Hva {verb} noen?"
        targets = [i//4 % 2, 1-i//4 % 2]
        for gold in targets:
            parts = []
            for j in (0,1):
                parts.append(patterns_here[j].format(
                    p=f"[p:{people[j]}]", o=f"[o:{items[j]}]",
                    v=a if j == gold or kind == "negation" else b,
                    n=" ikke" if j != gold and kind == "negation" else "",
                ))
            result.append(Example(f"{split}:{i}",kind,role,
                                  ". ".join(parts)+".",question(a),gold))
            if split == "train" and kind == "action":
                # Same source, opposite answer: the question must matter.
                result.append(Example(f"{split}:{i}:reciprocal",kind,role,
                                      ". ".join(parts)+".",question(b),1-gold))
    return tuple(result)


def text_chunks(row):
    return TAG.split(row.scene)[::3] + [row.question]


def lexemes(text):
    # Keep the action word's encoding independent of the clause or question
    # around it. Punctuation is a separate token candidate, not part of it.
    return LEXEME.findall(text.casefold())


def encode_words(tok, text):
    return [token for s in lexemes(text) for token in tok.encode(s)]


def fit_tokenizer(rows):
    if not rows or any(not row.group.startswith("train:") for row in rows):
        raise ValueError("Tokenizer input must come exclusively from training")
    return learn([word for row in rows for part in text_chunks(row) for word in lexemes(part)],
                 vocab_size=384)


def pack(row, tok):
    tokens, options, surfaces = [BOS], [], []
    tags = defaultdict(list)
    if (row.role not in ("p","o") or not row.question.strip()
            or len(row.scene)+len(row.question)>4096):
        raise ValueError("Expected a short scene and a person or object question")
    last = 0
    for m in TAG.finditer(row.scene):
        tokens.extend(encode_words(tok,row.scene[last:m.start()]))
        surface = m[2].strip()
        tags[m[1]].append(surface.casefold())
        if m[1] == row.role:
            options.append(len(tokens))
            surfaces.append(surface)
        tokens.append(tok.vocab_size + (m[1] == "o"))
        last = m.end()
    tokens += encode_words(tok,row.scene[last:])+[EOS]+encode_words(tok,row.question)+[EOS]
    if any(len(tags[k]) != 2 or len(set(tags[k])) != 2 or "" in tags[k] for k in ("p","o")):
        raise ValueError("Reader requires two distinct person and two distinct object spans")
    if len(tokens) > 96:
        raise ValueError("Scene is too long; do not truncate the evidence")
    return (tokens, options, surfaces, row)


def make_batch(rows):
    width = max(len(r[0]) for r in rows)
    x = torch.tensor([r[0]+[PAD]*(width-len(r[0])) for r in rows])
    opt = torch.tensor([r[1] for r in rows])
    end = torch.tensor([len(r[0])-1 for r in rows])
    y = torch.tensor([r[3].target for r in rows])
    return x,opt,end,y


class RoleReader(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.token = nn.Embedding(vocab+2,48,padding_idx=PAD)
        self.pos = nn.Embedding(96,48)
        self.stack = nn.TransformerEncoder(nn.TransformerEncoderLayer(
            48,4,96,dropout=0,batch_first=True,norm_first=True),
            num_layers=2,enable_nested_tensor=False)
        self.score = nn.Sequential(nn.Linear(96,48),nn.GELU(),nn.Linear(48,1))

    def forward(self, x, opt, end):
        ctx = self.token(x)+self.pos(torch.arange(x.shape[1],device=x.device))
        h = self.stack(ctx, src_key_padding_mask=x==PAD)
        row = torch.arange(x.shape[0],device=x.device)
        evidence = h[row[:,None],opt]
        question = h[row,end][:,None,:].expand_as(evidence)
        return self.score(torch.cat((evidence,question),dim=-1)).squeeze(-1)


def report_predictions(rows, predict):
    hits, totals = Counter(), Counter()
    pairs = defaultdict(list)
    for row, guess in zip(rows,predict,strict=True):
        case = row[3]
        good = guess == case.target
        pairs[case.group].append(good)
        for name in ("all",case.kind,{"p":"person","o":"object"}[case.role]):
            totals[name] += 1
            hits[name] += good
    return {"questions": totals["all"],"correct": hits["all"],
            "pairs":len(pairs),"complete_pairs":sum(v==[True,True] for v in pairs.values()),
            "by_kind":{k:{"correct":hits[k],"questions":totals[k]} for k in totals if k!="all"}}


@torch.no_grad()
def predict_rows(model, rows):
    model.eval()
    predictions = []
    for i in range(0,len(rows),64):
        x,opt,end,_ = make_batch(rows[i:i+64])
        predictions.extend(model(x,opt,end).argmax(dim=1).tolist())
    return predictions


def train_experiment(out, steps=600, seed=42):
    if steps < 1:
        raise ValueError("Use at least one training step")
    out = Path(out)
    if out.exists():
        raise FileExistsError(out)
    train = make_examples("train",1024)
    tok = fit_tokenizer(train)
    data = [pack(r,tok) for r in train]
    val = [pack(r,tok) for r in make_examples("validation",64)]
    torch.manual_seed(seed)
    torch.set_num_threads(2)
    model = RoleReader(tok.vocab_size)
    rng = random.Random(seed)
    opt = torch.optim.AdamW(model.parameters(),lr=0.001)
    before = report_predictions(val,predict_rows(model,val))
    for _ in range(steps):
        model.train()
        x,which,end,y = make_batch([rng.choice(data) for _ in range(32)])
        loss = nn.functional.cross_entropy(model(x,which,end),y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(),1)
        opt.step()
    report = {"mode":"annotated-synthetic-scenes","seed":seed,"steps":steps,
              "parameters":sum(p.numel() for p in model.parameters()),
              "training_rows":len(train),"validation_before_training":before,
              "validation":report_predictions(val,predict_rows(model,val)),
              "first_candidate":report_predictions(val,[0]*len(val)),
              "longest_train_input":max(len(r[0]) for r in data)}
    out.mkdir(parents=True,exist_ok=False)
    token_bytes = (json.dumps(tok.merges)+"\n").encode("utf-8")
    (out/"tokenizer.json").write_bytes(token_bytes)
    torch.save({"format":FORMAT,"tokenizer_sha256":hashlib.sha256(token_bytes).hexdigest(),
                "weights":model.state_dict()},out/"reader.pt")
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report


def load_reader(root):
    root = Path(root)
    raw = (root/"tokenizer.json").read_bytes()
    tok = Tokenizer(json.loads(raw))
    torch.set_num_threads(2)
    checkpoint = torch.load(root/"reader.pt",map_location="cpu",weights_only=True)
    if (checkpoint.get("format") != FORMAT
            or checkpoint.get("tokenizer_sha256") != hashlib.sha256(raw).hexdigest()):
        raise ValueError("Reader checkpoint format or tokenizer checksum mismatch")
    model = RoleReader(tok.vocab_size)
    model.load_state_dict(checkpoint["weights"],strict=True)
    return model,tok


def select_span(root, scene, question, role):
    model,tok = load_reader(root)
    row = pack(Example("demo","unknown",role,scene,question,0),tok)
    guess, = predict_rows(model,[row])
    return {"mode":"annotated-synthetic-experiment",
            "source":TAG.sub(lambda m:m[2],scene),"question":question,
            "selected_span":row[2][guess]}


def test_experiment(root, split="test"):
    model,tok = load_reader(root)
    rows = [pack(r,tok) for r in make_examples(split,64)]
    guess = predict_rows(model,rows)
    result = {"split":split,"model":report_predictions(rows,guess),
              "first_candidate":report_predictions(rows,[0]*len(rows)),
              "longest_input":max(len(r[0]) for r in rows)}
    sample = []
    for i in (4,5):
        _,_,words,case = rows[i]
        sample.append(dict(scene=TAG.sub(lambda m:m[2],case.scene),question=case.question,
                           selected=words[guess[i]],expected=words[case.target]))
    result["example_pair"] = sample
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command",required=True)
    tr=sub.add_parser("train")
    tr.add_argument("--out",type=Path,required=True)
    tr.add_argument("--steps",type=int,default=600)
    tr.add_argument("--seed",type=int,default=42)
    te=sub.add_parser("evaluate")
    te.add_argument("checkpoint_dir",type=Path)
    te.add_argument("--split",choices=("validation","test"),default="validation")
    ask=sub.add_parser("ask")
    ask.add_argument("checkpoint_dir",type=Path)
    ask.add_argument("--scene",required=True)
    ask.add_argument("--question",required=True)
    ask.add_argument("--role",choices=("person","object"),required=True)
    evidence=sub.add_parser("evidence")
    evidence.add_argument("--scene",required=True)
    evidence.add_argument("--question",required=True)
    a=p.parse_args()
    if a.command=="train":
        report = train_experiment(a.out,a.steps,a.seed)
    elif a.command=="evaluate":
        report = test_experiment(a.checkpoint_dir,a.split)
    elif a.command=="ask":
        report = select_span(a.checkpoint_dir,a.scene,a.question,
                             "p" if a.role=="person" else "o")
    else:
        report = source_answer(a.scene,a.question)
    print(json.dumps(report,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
